"""
Unified Dataset Loader - Supports HuggingFace and Local JSON datasets
No ML model training required - Pure retrieval based system
"""

import logging
import json
import os
import re
from typing import List, Dict, Optional
import pandas as pd
from difflib import SequenceMatcher

logger = logging.getLogger(__name__)


class UnifiedDatasetLoader:
    """
    Loads and searches both HuggingFace Indian Law Q&A dataset and local JSON dataset.
    Uses a unified search interface with no training required.
    """

    def __init__(self):
        """Initialize and load available datasets."""
        self.huggingface_df = None
        self.json_laws = []
        self.is_loaded = False
        self.data_sources = []
        
        # Try to load both datasets
        self._load_json_dataset()
        self._load_huggingface_dataset()
        
        if self.huggingface_df is not None or len(self.json_laws) > 0:
            self.is_loaded = True
            logger.info(f"✓ Datasets loaded successfully. Sources: {self.data_sources}")

    def _load_json_dataset(self):
        """Load the local Indian laws JSON dataset."""
        try:
            json_path = os.path.join(os.path.dirname(__file__), '..', '..', 'indian_laws_dataset.json')
            
            if os.path.exists(json_path):
                with open(json_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.json_laws = data.get('laws', [])
                
                logger.info(f"✓ Loaded {len(self.json_laws)} laws from JSON dataset")
                self.data_sources.append('Local JSON Dataset')
            else:
                logger.warning(f"JSON dataset not found at {json_path}")
                
        except Exception as e:
            logger.error(f"Failed to load JSON dataset: {e}")

    def _load_huggingface_dataset(self):
        """Load the HuggingFace Indian law dataset (optional but recommended)."""
        try:
            logger.info("Loading HuggingFace Indian law dataset...")
            from datasets import load_dataset
            
            dataset = load_dataset("viber1/indian-law-dataset")
            
            if 'train' in dataset:
                self.huggingface_df = dataset['train'].to_pandas()
            else:
                first_split = list(dataset.keys())[0]
                self.huggingface_df = dataset[first_split].to_pandas()
            
            logger.info(f"✓ Loaded {len(self.huggingface_df)} records from HuggingFace")
            self.data_sources.append('HuggingFace Dataset (24,607 Q&A)')
            
        except Exception as e:
            logger.warning(f"HuggingFace dataset not available: {e}. Using JSON dataset only.")

    def _calculate_relevance(self, query: str, text: str) -> float:
        """
        Calculate relevance score using improved algorithm.
        """
        if not text or not query:
            return 0.0
        
        query_lower = query.lower()
        text_lower = str(text).lower()
        
        # Exact phrase match
        if query_lower in text_lower:
            return 1.0
        
        # Stop words to filter
        stop_words = {
            'what', 'is', 'the', 'a', 'an', 'for', 'in', 'on', 'at', 'to', 'by', 
            'from', 'and', 'or', 'can', 'could', 'would', 'will', 'do', 'does',
            'how', 'when', 'where', 'why', 'which', 'if', 'are', 'am', 'be', 'been'
        }
        
        # Extract meaningful keywords
        query_words = [w for w in query_lower.split() if w.strip() and w not in stop_words and len(w) > 2]
        
        if not query_words:
            return 0.0
        
        # Important law keywords
        important_keywords = {
            'ipc', 'section', 'punishment', 'offense', 'offence', 'crime', 
            'theft', 'murder', 'assault', 'defense', 'defence', 'right',
            'article', 'constitution', 'law', 'legal', 'warrant', 'arrest',
            'rape', 'dowry', 'defamation', 'cheating', 'fraud'
        }
        
        # Keyword matching
        keyword_matches = sum(1 for w in query_words if w in text_lower)
        keyword_score = keyword_matches / len(query_words) if query_words else 0.0
        
        # Important keywords boost
        important_match_score = 0.0
        for word in query_words:
            if word in important_keywords and word in text_lower:
                important_match_score += 1.0
        
        important_match_score = important_match_score / max(len([w for w in query_words if w in important_keywords]), 1)
        
        # Sequence matching
        sequence_score = SequenceMatcher(None, query_lower, text_lower[:800]).ratio()
        
        # Combined score
        combined_score = (
            keyword_score * 0.25 +
            important_match_score * 0.40 +
            sequence_score * 0.35
        )
        
        return combined_score

    def search_law(self, query: str, top_k: int = 3) -> List[Dict]:
        """
        Search for relevant laws across all datasets.
        
        Args:
            query: Search query
            top_k: Number of results to return
            
        Returns:
            List of matching laws with relevance scores
        """
        if not self.is_loaded:
            logger.warning("No datasets loaded")
            return []

        exact_section_match = self._find_exact_json_section_match(query)
        if exact_section_match:
            related_results: List[Dict] = []

            if self.json_laws:
                related_results.extend(self._search_json(query, top_k))

            if self.huggingface_df is not None:
                related_results.extend(self._search_huggingface(query, top_k))

            filtered_related = []
            exact_section = str(exact_section_match.get('section', '')).strip().lower()
            for result in related_results:
                section = str(result.get('section', '')).strip().lower()
                if section and section == exact_section:
                    continue
                filtered_related.append(result)

            filtered_related.sort(key=lambda x: x['relevance_score'], reverse=True)
            return [exact_section_match] + filtered_related[: max(top_k - 1, 0)]
        
        all_results = []
        
        # Search JSON dataset
        if self.json_laws:
            results = self._search_json(query, top_k)
            all_results.extend(results)
        
        # Search HuggingFace dataset
        if self.huggingface_df is not None:
            results = self._search_huggingface(query, top_k)
            all_results.extend(results)
        
        # Sort by relevance and return top k
        all_results.sort(key=lambda x: x['relevance_score'], reverse=True)
        return all_results[:top_k]

    def _extract_section_number(self, query: str) -> Optional[str]:
        """Extract section number from queries like 'IPC Section 420' or 'Section 420'."""
        if not query:
            return None

        query_lower = query.lower().strip()
        patterns = [
            r'\b(?:ipc|bns)\s*(?:section\s*)?(\d+[a-z]?)\b',
            r'\bsection\s*(\d+[a-z]?)\b',
        ]

        for pattern in patterns:
            match = re.search(pattern, query_lower)
            if match:
                return match.group(1).upper()
        return None

    def _find_exact_json_section_match(self, query: str) -> Optional[Dict]:
        """Return an exact JSON law match for requested section number, if present."""
        if not self.json_laws:
            return None

        section_number = self._extract_section_number(query)
        if not section_number:
            return None

        for law in self.json_laws:
            section_text = str(law.get('section', '')).strip().lower()
            if not section_text:
                continue

            if re.search(rf'\bsection\s*{re.escape(section_number.lower())}\b', section_text):
                return {
                    'source': 'JSON Dataset',
                    'section': law.get('section', ''),
                    'title': law.get('title', ''),
                    'description': law.get('description', ''),
                    'punishment': law.get('punishment', ''),
                    'act': law.get('act', 'Indian Penal Code'),
                    'relevance_score': 1.0
                }

        return None

    def _search_json(self, query: str, top_k: int) -> List[Dict]:
        """Search the JSON laws dataset."""
        scores = []
        
        for law in self.json_laws:
            # Combine all searchable fields
            combined_text = f"{law.get('section', '')} {law.get('title', '')} {law.get('description', '')} {' '.join(law.get('keywords', []))}"
            
            score = self._calculate_relevance(query, combined_text)
            scores.append((law, score))
        
        # Sort and return top results
        scores.sort(key=lambda x: x[1], reverse=True)
        
        results = []
        for law, score in scores[:top_k]:
            if score > 0.25:
                results.append({
                    'source': 'JSON Dataset',
                    'section': law.get('section', ''),
                    'title': law.get('title', ''),
                    'description': law.get('description', ''),
                    'punishment': law.get('punishment', ''),
                    'act': law.get('act', 'Indian Penal Code'),
                    'relevance_score': round(score, 3)
                })
        
        return results

    def _search_huggingface(self, query: str, top_k: int) -> List[Dict]:
        """Search the HuggingFace Q&A dataset."""
        if self.huggingface_df is None:
            return []
        
        scores = []
        
        for idx, row in self.huggingface_df.iterrows():
            instruction = str(row.get('Instruction', ''))
            response = str(row.get('Response', ''))
            
            # Calculate relevance based on instruction similarity
            instruction_score = self._calculate_relevance(query, instruction)
            response_score = self._calculate_relevance(query, response) * 0.5
            
            combined_score = max(instruction_score, response_score)
            scores.append((idx, combined_score))
        
        scores.sort(key=lambda x: x[1], reverse=True)
        
        results = []
        for idx, score in scores[:top_k]:
            if score > 0.25:
                row = self.huggingface_df.iloc[idx]
                results.append({
                    'source': 'HuggingFace Q&A',
                    'instruction': str(row.get('Instruction', '')),
                    'response': str(row.get('Response', '')),
                    'relevance_score': round(score, 3)
                })
        
        return results

    def get_dataset_info(self) -> Dict:
        """Get information about loaded datasets."""
        return {
            "loaded": self.is_loaded,
            "sources": self.data_sources,
            "json_laws_count": len(self.json_laws),
            "huggingface_records": len(self.huggingface_df) if self.huggingface_df is not None else 0
        }


# Global instance
_dataset_loader = None


def get_dataset_loader() -> UnifiedDatasetLoader:
    """Get the global dataset loader instance (singleton pattern)."""
    global _dataset_loader
    
    if _dataset_loader is None:
        _dataset_loader = UnifiedDatasetLoader()
    
    return _dataset_loader
