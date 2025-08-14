"""Dgraph database client for storing extracted entities and relationships."""

import json
from typing import Dict, List, Optional
from urllib.parse import urlparse

import pydgraph
from loguru import logger

from .models import DgraphConfig, Entity, ExtractedData, Relationship


class DgraphClient:
    """Client for interacting with Dgraph database."""
    
    def __init__(self, config: DgraphConfig):
        """Initialize Dgraph client with configuration."""
        self.config = config
        self.client_stub = None
        self.client = None
        self._connect()
    
    def _connect(self) -> None:
        """Establish connection to Dgraph."""
        try:
            # Parse connection string if provided
            if self.config.connection_string.startswith('dgraph://'):
                parsed = urlparse(self.config.connection_string)
                host = parsed.hostname or self.config.alpha_host
                port = parsed.port or self.config.alpha_port
            else:
                host = self.config.alpha_host
                port = self.config.alpha_port
            
            # Create client stub
            self.client_stub = pydgraph.DgraphClientStub(
                addr=f"{host}:{port}",
                use_tls=self.config.use_tls
            )
            
            # Create client
            self.client = pydgraph.DgraphClient(self.client_stub)
            
            # Test connection
            self._test_connection()
            
            # Initialize schema
            self._setup_schema()
            
            logger.success(f"Connected to Dgraph at {host}:{port}")
            
        except Exception as e:
            logger.error(f"Failed to connect to Dgraph: {e}")
            raise
    
    def _test_connection(self) -> None:
        """Test the Dgraph connection."""
        try:
            txn = self.client.txn(read_only=True)
            query = "{ q(func: has(dgraph.type)) { count(uid) } }"
            res = txn.query(query)
            txn.discard()
            logger.info("Dgraph connection test successful")
        except Exception as e:
            logger.error(f"Dgraph connection test failed: {e}")
            raise
    
    def _setup_schema(self) -> None:
        """Set up the Dgraph schema for entities and relationships."""
        schema = """
        # Entity types
        type Entity {
            entity.name
            entity.type
            entity.properties
            entity.source_text
            entity.confidence
            entity.start_position
            entity.end_position
        }
        
        type Document {
            document.id
            document.title
            document.entities
            document.metadata
            document.extraction_timestamp
            document.model_used
        }
        
        # Predicates
        entity.name: string @index(exact, term, trigram) .
        entity.type: string @index(exact) .
        entity.properties: string .
        entity.source_text: string .
        entity.confidence: float .
        entity.start_position: int .
        entity.end_position: int .
        
        document.id: string @index(exact) .
        document.title: string @index(term, trigram) .
        document.entities: [uid] @reverse .
        document.metadata: string .
        document.extraction_timestamp: datetime .
        document.model_used: string .
        
        # Relationship predicates (dynamic based on relationship types)
        related_to: [uid] @reverse .
        """
        
        try:
            op = pydgraph.Operation(schema=schema)
            self.client.alter(op)
            logger.info("Dgraph schema initialized")
        except Exception as e:
            logger.error(f"Failed to set up Dgraph schema: {e}")
            raise
    
    def drop_all(self) -> None:
        """Drop all data in Dgraph. Use with caution!"""
        if self.config.drop_all:
            try:
                op = pydgraph.Operation(drop_all=True)
                self.client.alter(op)
                logger.warning("Dropped all data from Dgraph")
                # Re-setup schema after dropping
                self._setup_schema()
            except Exception as e:
                logger.error(f"Failed to drop all data: {e}")
                raise
        else:
            logger.warning("Drop all is disabled in configuration")
    
    def store_extracted_data(self, extracted_data: ExtractedData) -> Dict[str, str]:
        """Store extracted entities and relationships in Dgraph."""
        logger.info(f"Storing data for document: {extracted_data.document_id}")
        
        try:
            txn = self.client.txn()
            
            # Store entities first
            entity_uids = self._store_entities(txn, extracted_data.entities)
            
            # Store relationships
            self._store_relationships(txn, extracted_data.relationships, entity_uids)
            
            # Store document metadata
            doc_uid = self._store_document(txn, extracted_data, list(entity_uids.values()))
            
            # Commit transaction
            commit_response = txn.commit()
            
            logger.success(f"Stored {len(extracted_data.entities)} entities and "
                         f"{len(extracted_data.relationships)} relationships for document {extracted_data.document_id}")
            
            return {
                "document_uid": doc_uid,
                "entity_uids": entity_uids,
                "commit_response": str(commit_response)
            }
            
        except Exception as e:
            logger.error(f"Failed to store extracted data: {e}")
            txn.discard()
            raise
    
    def _store_entities(self, txn, entities: List[Entity]) -> Dict[str, str]:
        """Store entities in Dgraph and return mapping of entity names to UIDs."""
        entity_uids = {}
        
        for entity in entities:
            try:
                # Check if entity already exists
                existing_uid = self._find_existing_entity(txn, entity.name, entity.type)
                
                if existing_uid:
                    entity_uids[entity.name] = existing_uid
                    logger.debug(f"Entity {entity.name} already exists with UID {existing_uid}")
                else:
                    # Create new entity
                    entity_data = {
                        "dgraph.type": "Entity",
                        "entity.name": entity.name,
                        "entity.type": entity.type,
                        "entity.properties": json.dumps(entity.properties) if entity.properties else "{}",
                    }
                    
                    if entity.source_text:
                        entity_data["entity.source_text"] = entity.source_text
                    if entity.confidence is not None:
                        entity_data["entity.confidence"] = entity.confidence
                    if entity.start_position is not None:
                        entity_data["entity.start_position"] = entity.start_position
                    if entity.end_position is not None:
                        entity_data["entity.end_position"] = entity.end_position
                    
                    # Assign a temporary UID
                    temp_uid = f"_:entity_{len(entity_uids)}"
                    entity_data["uid"] = temp_uid
                    
                    # Mutate
                    mutation = pydgraph.Mutation(set_json=json.dumps(entity_data).encode('utf-8'))
                    assigned = txn.mutate(mutation)
                    
                    # Get the assigned UID
                    if temp_uid in assigned.uids:
                        real_uid = assigned.uids[temp_uid]
                        entity_uids[entity.name] = real_uid
                        logger.debug(f"Created entity {entity.name} with UID {real_uid}")
                    
            except Exception as e:
                logger.error(f"Failed to store entity {entity.name}: {e}")
        
        return entity_uids
    
    def _find_existing_entity(self, txn, name: str, entity_type: str) -> Optional[str]:
        """Find existing entity by name and type."""
        try:
            query = f"""
            {{
                entities(func: eq(entity.name, "{name}")) @filter(eq(entity.type, "{entity_type}")) {{
                    uid
                }}
            }}
            """
            
            res = txn.query(query)
            result = json.loads(res.json)
            
            if result.get("entities") and len(result["entities"]) > 0:
                return result["entities"][0]["uid"]
            
        except Exception as e:
            logger.error(f"Error finding existing entity {name}: {e}")
        
        return None
    
    def _store_relationships(self, txn, relationships: List[Relationship], entity_uids: Dict[str, str]) -> None:
        """Store relationships between entities."""
        for relationship in relationships:
            try:
                source_uid = entity_uids.get(relationship.source_entity)
                target_uid = entity_uids.get(relationship.target_entity)
                
                if not source_uid or not target_uid:
                    logger.warning(f"Skipping relationship {relationship.relationship_type} - "
                                 f"missing entity UIDs: {relationship.source_entity} -> {relationship.target_entity}")
                    continue
                
                # Create relationship predicate name
                predicate_name = self._normalize_predicate_name(relationship.relationship_type)
                
                # Create the relationship
                rel_data = {
                    "uid": source_uid,
                    predicate_name: {
                        "uid": target_uid
                    }
                }
                
                # Add relationship properties if any
                if relationship.properties:
                    rel_data[f"{predicate_name}.properties"] = json.dumps(relationship.properties)
                
                mutation = pydgraph.Mutation(set_json=json.dumps(rel_data).encode('utf-8'))
                txn.mutate(mutation)
                
                logger.debug(f"Created relationship {relationship.relationship_type}: "
                           f"{relationship.source_entity} -> {relationship.target_entity}")
                
            except Exception as e:
                logger.error(f"Failed to store relationship {relationship.relationship_type}: {e}")
    
    def _store_document(self, txn, extracted_data: ExtractedData, entity_uids: List[str]) -> str:
        """Store document metadata."""
        try:
            doc_data = {
                "dgraph.type": "Document",
                "document.id": extracted_data.document_id,
                "document.entities": [{"uid": uid} for uid in entity_uids],
                "document.metadata": json.dumps(extracted_data.metadata),
                "document.model_used": extracted_data.model_used or "",
            }
            
            if extracted_data.document_title:
                doc_data["document.title"] = extracted_data.document_title
            
            if extracted_data.extraction_timestamp:
                doc_data["document.extraction_timestamp"] = extracted_data.extraction_timestamp
            
            temp_uid = "_:document_0"
            doc_data["uid"] = temp_uid
            
            mutation = pydgraph.Mutation(set_json=json.dumps(doc_data).encode('utf-8'))
            assigned = txn.mutate(mutation)
            
            return assigned.uids.get(temp_uid, temp_uid)
            
        except Exception as e:
            logger.error(f"Failed to store document metadata: {e}")
            raise
    
    def _normalize_predicate_name(self, name: str) -> str:
        """Normalize relationship type to valid Dgraph predicate name."""
        # Replace spaces and special characters with underscores
        normalized = name.lower().replace(' ', '_').replace('-', '_')
        # Remove any non-alphanumeric characters except underscores
        normalized = ''.join(c for c in normalized if c.isalnum() or c == '_')
        return normalized or "related_to"
    
    def query_entities(self, entity_type: Optional[str] = None, limit: int = 100) -> List[Dict]:
        """Query entities from Dgraph."""
        try:
            txn = self.client.txn(read_only=True)
            
            if entity_type:
                query = f"""
                {{
                    entities(func: eq(entity.type, "{entity_type}"), first: {limit}) {{
                        uid
                        entity.name
                        entity.type
                        entity.properties
                        entity.confidence
                    }}
                }}
                """
            else:
                query = f"""
                {{
                    entities(func: has(entity.name), first: {limit}) {{
                        uid
                        entity.name
                        entity.type
                        entity.properties
                        entity.confidence
                    }}
                }}
                """
            
            res = txn.query(query)
            result = json.loads(res.json)
            txn.discard()
            
            return result.get("entities", [])
            
        except Exception as e:
            logger.error(f"Failed to query entities: {e}")
            return []
    
    def close(self) -> None:
        """Close the Dgraph connection."""
        if self.client_stub:
            self.client_stub.close()
            logger.info("Dgraph connection closed")