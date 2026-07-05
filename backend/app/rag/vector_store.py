import json
import numpy as np
import logging
from pathlib import Path
from typing import List, Dict, Any, Tuple
from google import genai
from google.genai.errors import APIError
from backend.app.config import VECTOR_STORE_PATH, SCHEMES_DATA_PATH, GEMINI_API_KEY

logger = logging.getLogger("vector_store")
logging.basicConfig(level=logging.INFO)

# Default Government Schemes to seed if data directory is empty
DEFAULT_SCHEMES = [
    {
        "title": "Pradhan Mantri Kisan Samman Nidhi (PM-KISAN)",
        "description": "Income support scheme of Rs. 6,000 per year in three equal installments of Rs. 2,000 to all landholding farmer families in the country.",
        "benefits": "Financial support of ₹6,000 annually directly deposited into bank accounts.",
        "eligibility": "All landholding farmer families. Requires land ownership records, Aadhaar, and bank account.",
        "tags": ["income support", "financial aid", "cash transfer", "subsidy", "pm-kisan"]
    },
    {
        "title": "Pradhan Mantri Fasal Bima Yojana (PMFBY)",
        "description": "A government-sponsored crop insurance scheme that integrates multiple stakeholders and provides comprehensive risk insurance cover for crops against natural calamities, pests, and diseases.",
        "benefits": "Insurance cover against crop failure. Uniform low premium of only 2% for Kharif crops, 1.5% for Rabi crops, and 5% for commercial/horticultural crops.",
        "eligibility": "All farmers growing notified crops in notified areas. Loaner farmers are covered automatically; non-loaner farmers can opt-in.",
        "tags": ["insurance", "crop cover", "calamity", "risk", "damage", "subsidy", "pmfby"]
    },
    {
        "title": "Pradhan Mantri Krishi Sinchayee Yojana (PMKSY) - Per Drop More Crop",
        "description": "Focuses on improving water-use efficiency at the farm level through micro-irrigation systems like drip irrigation and sprinkler irrigation systems.",
        "benefits": "Financial assistance/subsidy up to 55% for small and marginal farmers, and 45% for other farmers to install drip or sprinkler systems.",
        "eligibility": "Farmers who own land or have lease agreements. Cooperative societies, self-help groups can also apply.",
        "tags": ["irrigation", "water", "drip irrigation", "sprinkler", "subsidy", "pmksy"]
    },
    {
        "title": "Soil Health Card Scheme",
        "description": "Helps state governments to issue Soil Health Cards to all farmers in the country. The card provides details of N, P, K, pH, moisture, and micro-nutrients of their soil and fertilizer recommendations.",
        "benefits": "Free soil testing and customized recommendations for fertilizer application to improve crop yield and soil health.",
        "eligibility": "All farmers across India are eligible to get their soil tested and receive cards.",
        "tags": ["soil testing", "soil health card", "fertilizer recommendation", "nutrients", "npk"]
    },
    {
        "title": "Sub-Mission on Agricultural Mechanization (SMAM)",
        "description": "Promotes the purchase and usage of modern agricultural machinery and equipment among small and marginal farmers.",
        "benefits": "Subsidies ranging from 40% to 50% for purchasing tractors, power tillers, seed drills, harvesters, and rotavators.",
        "eligibility": "Individual farmers, self-help groups, and cooperative societies, with preference to small, marginal, and women farmers.",
        "tags": ["machinery", "tractor", "equipment", "subsidy", "mechanization", "tools"]
    },
    {
        "title": "Paramparagat Krishi Vikas Yojana (PKVY)",
        "description": "Supports and promotes organic farming in India through a cluster approach. Focuses on soil health improvement and chemical-free farming.",
        "benefits": "Financial assistance of ₹50,000 per hectare for 3 years, out of which ₹31,000 is given directly for organic inputs (seeds, bio-fertilizers).",
        "eligibility": "Farmers willing to form clusters of 20 or more and adopt organic farming practices.",
        "tags": ["organic farming", "bio-fertilizer", "chemical-free", "cluster", "subsidy", "pkvy"]
    },
    {
        "title": "Kisan Credit Card (KCC) Scheme",
        "description": "Provides farmers with timely and hassle-free access to short-term credit/loans for cultivating crops, buying seeds, fertilizers, and meeting domestic needs.",
        "benefits": "Low-interest loans (interest rate around 4% after subvention) up to ₹3 lakhs without collateral for up to ₹1.6 lakhs.",
        "eligibility": "All farmers, including owner-cultivators, tenant farmers, sharecroppers, and self-help groups of farmers.",
        "tags": ["loan", "credit", "cash", "low interest", "bank loan", "kcc"]
    }
]

class LocalVectorStore:
    def __init__(self):
        self.db_path = Path(VECTOR_STORE_PATH)
        self.data_path = Path(SCHEMES_DATA_PATH)
        self.documents: List[Dict[str, Any]] = []
        self.vectors: List[List[float]] = []
        self.load()
        
    def get_client(self) -> Optional[genai.Client]:
        """Gets the Gemini client if API key is configured."""
        if not GEMINI_API_KEY:
            return None
        try:
            return genai.Client(api_key=GEMINI_API_KEY)
        except Exception as e:
            logger.error(f"Failed to initialize Gemini Client: {e}")
            return None

    def load(self):
        """Loads vectors and documents from disk, or seeds default data."""
        # Check if we need to seed the base raw data
        if not self.data_path.exists():
            self.data_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.data_path, "w", encoding="utf-8") as f:
                json.dump(DEFAULT_SCHEMES, f, indent=2)
                
        if self.db_path.exists():
            try:
                with open(self.db_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self.documents = data.get("documents", [])
                    self.vectors = data.get("vectors", [])
                    logger.info(f"Loaded {len(self.documents)} vector documents from {self.db_path}")
                    return
            except Exception as e:
                logger.error(f"Error loading vector db: {e}. Rebuilding...")

        # If vector store doesn't exist, we will index the schemes
        self.build_index()

    def save(self):
        """Saves current state to file."""
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.db_path, "w", encoding="utf-8") as f:
            json.dump({
                "documents": self.documents,
                "vectors": self.vectors
            }, f, indent=2)
        logger.info(f"Saved vector database with {len(self.documents)} records.")

    def get_embedding(self, text: str) -> Optional[List[float]]:
        """Calls Gemini API to get text embedding."""
        client = self.get_client()
        if not client:
            return None
        try:
            response = client.models.embed_content(
                model="text-embedding-004",
                contents=text
            )
            return response.embeddings[0].values
        except APIError as e:
            logger.error(f"Gemini API Embedding error: {e}")
            return None
        except Exception as e:
            logger.error(f"Unexpected embedding error: {e}")
            return None

    def build_index(self):
        """Builds vector database by embedding the seeded schemes list."""
        logger.info("Building vector index...")
        self.documents = []
        self.vectors = []
        
        # Load raw schemes
        try:
            with open(self.data_path, "r", encoding="utf-8") as f:
                schemes = json.load(f)
        except Exception as e:
            logger.error(f"Could not load schemes raw data: {e}")
            schemes = DEFAULT_SCHEMES

        for index, scheme in enumerate(schemes):
            # Text to embed
            content_text = f"Title: {scheme['title']}\nDescription: {scheme['description']}\nBenefits: {scheme['benefits']}\nEligibility: {scheme['eligibility']}"
            
            embedding = None
            if GEMINI_API_KEY:
                embedding = self.get_embedding(content_text)
                
            doc_record = {
                "id": index,
                "title": scheme["title"],
                "description": scheme["description"],
                "benefits": scheme["benefits"],
                "eligibility": scheme["eligibility"],
                "tags": scheme.get("tags", []),
                "content": content_text
            }
            
            self.documents.append(doc_record)
            # If embedding fails or key is missing, store None. We will fall back to keyword search.
            self.vectors.append(embedding if embedding else [])
            
        self.save()

    def keyword_search(self, query: str, limit: int = 3) -> List[Dict[str, Any]]:
        """A simple fallback search using overlap keyword count."""
        logger.info("Using keyword search fallback")
        query_words = set(query.lower().split())
        scored_docs = []
        
        for doc in self.documents:
            # Score based on how many query words are found in the content or tags
            content_words = set(doc["content"].lower().split())
            tags = [tag.lower() for tag in doc.get("tags", [])]
            
            score = len(query_words.intersection(content_words))
            for tag in tags:
                if tag in query.lower():
                    score += 2 # Extra points for tag match
            
            if score > 0:
                scored_docs.append((score, doc))
                
        # Sort by score descending
        scored_docs.sort(key=lambda x: x[0], reverse=True)
        return [doc for score, doc in scored_docs[:limit]]

    def search(self, query: str, limit: int = 3) -> List[Dict[str, Any]]:
        """Searches documents using cosine similarity or keyword fallback."""
        if not query or not self.documents:
            return []
            
        query_vector = self.get_embedding(query)
        
        # If API key is missing or embedding failed, or if we have no stored vectors
        if not query_vector or all(len(v) == 0 for v in self.vectors):
            return self.keyword_search(query, limit)
            
        # Cosine similarity calculations
        similarities = []
        q_vec = np.array(query_vector)
        q_norm = np.linalg.norm(q_vec)
        
        if q_norm == 0:
            return self.keyword_search(query, limit)
            
        for index, doc in enumerate(self.documents):
            doc_vec = self.vectors[index]
            if not doc_vec:
                similarities.append((0.0, doc))
                continue
                
            d_vec = np.array(doc_vec)
            d_norm = np.linalg.norm(d_vec)
            
            if d_norm == 0:
                similarities.append((0.0, doc))
                continue
                
            # Cosine similarity
            similarity = np.dot(q_vec, d_vec) / (q_norm * d_norm)
            similarities.append((float(similarity), doc))
            
        # Sort by similarity descending
        similarities.sort(key=lambda x: x[0], reverse=True)
        
        # Log top score
        if similarities:
            logger.info(f"Top RAG match similarity: {similarities[0][0]:.4f} - {similarities[0][1]['title']}")
            
        return [doc for score, doc in similarities[:limit]]
