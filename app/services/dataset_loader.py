"""
HuggingFace Dataset Loader for Indian Law Dataset.
Loads and caches the viber1/indian-law-dataset for quick searching.
"""

import logging
from typing import List, Dict, Optional
import pandas as pd
from datasets import load_dataset
from difflib import SequenceMatcher

logger = logging.getLogger(__name__)


class IndianLawDatasetLoader:
    """
    Handles loading and searching the Indian law dataset from HuggingFace.
    Dataset is loaded once on initialization and cached in memory.
    """

    def __init__(self):
        """Initialize and load the dataset from HuggingFace."""
        self.dataset = None
        self.df = None
        self.is_loaded = False
        self._load_dataset()

    def _load_dataset(self):
        """
        Load the Indian law dataset from HuggingFace.
        This is called once when the service initializes.
        """
        try:
            logger.info("Loading Indian law dataset from HuggingFace...")
            
            # Load dataset from HuggingFace
            # This may take a few moments on first run as it downloads the data
            self.dataset = load_dataset("viber1/indian-law-dataset")
            
            # Convert to pandas DataFrame for easier searching
            # Assuming the dataset has a 'train' split - adjust if needed
            if 'train' in self.dataset:
                self.df = self.dataset['train'].to_pandas()
            else:
                # If no train split, try to use the first available split
                first_split = list(self.dataset.keys())[0]
                self.df = self.dataset[first_split].to_pandas()
            
            self.is_loaded = True
            logger.info(f"✓ Dataset loaded successfully with {len(self.df)} records")
            
            # Log available columns for debugging
            logger.info(f"Available columns: {list(self.df.columns)}")
            
        except Exception as e:
            logger.error(f"Failed to load dataset: {e}")
            logger.warning("Dataset search will not be available")
            self.is_loaded = False

    def _calculate_relevance(self, query: str, text: str) -> float:
        """
        Calculate relevance score between query and text using improved algorithm.
        
        Args:
            query: User's search query
            text: Text field to compare against
            
        Returns:
            float: Relevance score between 0 and 1
        """
        if not text or not query:
            return 0.0
        
        # Normalize text for comparison
        query_lower = query.lower()
        text_lower = str(text).lower()
        
        # 1. EXACT PHRASE MATCH (highest priority)
        if query_lower in text_lower:
            return 1.0
        
        # 2. FILTER OUT COMMON STOP WORDS
        stop_words = {
            'what', 'is', 'the', 'a', 'an', 'for', 'in', 'on', 'at', 'to', 'by', 
            'from', 'and', 'or', 'can', 'could', 'would', 'will', 'do', 'does',
            'how', 'when', 'where', 'why', 'which', 'if', 'are', 'am', 'be', 'been'
        }
        
        # Extract meaningful words from query
        query_words = [w for w in query_lower.split() if w.strip() and w not in stop_words and len(w) > 2]
        text_words = set(text_lower.split())
        
        if not query_words:
            return 0.0
        
        # 3. KEYWORD DENSITY SCORE
        # Count how many query keywords appear in text
        keyword_matches = []
        for keyword in query_words:
            if keyword in text_words or keyword in text_lower:
                keyword_matches.append(keyword)
        
        keyword_score = len(keyword_matches) / len(query_words) if query_words else 0.0
        
        # 4. IMPORTANT KEYWORDS BOOST
        # Give higher weight to specific law-related keywords
        important_keywords = {'ipc', 'section', 'punishment', 'offense', 'offence', 'crime', 
                             'theft', 'murder', 'assault', 'defense', 'defence', 'right',
                             'article', 'constitution', 'law', 'legal', 'warrant', 'arrest'}
        
        important_match_score = 0.0
        for word in query_words:
            if word in important_keywords:
                if word in text_lower:
                    important_match_score += 1.0
        
        important_match_score = important_match_score / max(len([w for w in query_words if w in important_keywords]), 1)
        
        # 5. SUBSTRING MATCHING (for partial matches)
        substring_score = 0.0
        for keyword in query_words:
            if len(keyword) > 3 and keyword in text_lower:
                substring_score += 1.0
        
        substring_score = substring_score / max(len(query_words), 1)
        
        # 6. SEQUENTIAL MATCHING (fallback)
        sequence_score = SequenceMatcher(None, query_lower, text_lower[:800]).ratio()
        
        # 7. COMBINE SCORES WITH WEIGHTED AVERAGE
        # Important keywords get highest weight
        combined_score = (
            keyword_score * 0.25 +
            important_match_score * 0.40 +  # Highest weight for specific law terms
            substring_score * 0.20 +
            sequence_score * 0.15
        )
        
        return combined_score

    def search_law(self, query: str, top_k: int = 3) -> List[Dict]:
        """
        Search for relevant law entries based on the query.
        
        Dataset format: 'Instruction' (questions) and 'Response' (answers)
        
        Args:
            query: User's search query or question
            top_k: Number of top results to return (default: 3)
            
        Returns:
            List[Dict]: List of matching law records with relevance scores
        """
        if not self.is_loaded or self.df is None:
            logger.warning("Dataset not loaded, returning empty results")
            return []
        
        if not query or not query.strip():
            logger.warning("Empty query provided")
            return []
        
        try:
            # Check if this is the Q&A format dataset (Instruction/Response)
            has_instruction = 'Instruction' in self.df.columns
            has_response = 'Response' in self.df.columns
            
            if has_instruction and has_response:
                # Q&A format - search in Instructions, return Responses
                logger.info("Using Q&A format (Instruction/Response)")
                scores = []
                
                for idx, row in self.df.iterrows():
                    instruction = str(row.get('Instruction', ''))
                    response = str(row.get('Response', ''))
                    
                    # Calculate relevance based on instruction similarity
                    # Also check response for keyword matches
                    instruction_score = self._calculate_relevance(query, instruction)
                    response_score = self._calculate_relevance(query, response) * 0.5
                    
                    # Combined score (instruction match is more important)
                    combined_score = max(instruction_score, response_score)
                    
                    scores.append((idx, combined_score))
                
                # Sort by relevance score (descending)
                scores.sort(key=lambda x: x[1], reverse=True)
                
                # Get top k results with improved filtering
                results = []
                for idx, score in scores[:top_k]:
                    if score > 0.25:  # Increased threshold for better accuracy
                        row = self.df.iloc[idx]
                        results.append({
                            'instruction': str(row.get('Instruction', '')),
                            'response': str(row.get('Response', '')),
                            'relevance_score': round(score, 3)
                        })
                
                logger.info(f"Found {len(results)} relevant Q&A results for query: '{query}'")
                return results
            
            else:
                # Generic format - search all columns
                logger.info("Using generic format, searching all columns")
                text_columns = []
                for col in self.df.columns:
                    col_lower = col.lower()
                    if any(keyword in col_lower for keyword in 
                           ['text', 'description', 'content', 'law', 'section', 
                            'article', 'provision', 'clause', 'title']):
                        text_columns.append(col)
                
                if not text_columns:
                    text_columns = list(self.df.columns)
                
                logger.info(f"Searching in columns: {text_columns}")
                
                scores = []
                for idx, row in self.df.iterrows():
                    combined_text = " ".join([
                        str(row.get(col, '')) for col in text_columns
                    ])
                    score = self._calculate_relevance(query, combined_text)
                    scores.append((idx, score))
                
                scores.sort(key=lambda x: x[1], reverse=True)
                
                results = []
                for idx, score in scores[:top_k]:
                    if score > 0.1:
                        row = self.df.iloc[idx]
                        result = {}
                        for col in self.df.columns:
                            value = row.get(col)
                            if pd.notna(value):
                                result[col] = str(value)
                        result['relevance_score'] = round(score, 3)
                        results.append(result)
                
                logger.info(f"Found {len(results)} relevant results for query: '{query}'")
                return results
            
        except Exception as e:
            logger.error(f"Error during search: {e}")
            return []

    def get_dataset_info(self) -> Dict:
        """
        Get information about the loaded dataset.
        
        Returns:
            Dict: Dataset metadata and statistics
        """
        if not self.is_loaded or self.df is None:
            return {
                "loaded": False,
                "message": "Dataset not loaded"
            }
        
        return {
            "loaded": True,
            "total_records": len(self.df),
            "columns": list(self.df.columns),
            "sample_record": self.df.iloc[0].to_dict() if len(self.df) > 0 else {}
        }

    def get_by_section(self, section: str) -> Optional[Dict]:
        """
        Get a specific law by section number.
        
        Args:
            section: Section number to search for
            
        Returns:
            Dict: Law record if found, None otherwise
        """
        if not self.is_loaded or self.df is None:
            return None
        
        try:
            # Try to find a column that contains section information
            section_cols = [col for col in self.df.columns 
                          if 'section' in col.lower()]
            
            if not section_cols:
                logger.warning("No section column found in dataset")
                return None
            
            # Search in the first section column
            section_col = section_cols[0]
            matches = self.df[self.df[section_col].astype(str).str.contains(
                section, case=False, na=False
            )]
            
            if len(matches) > 0:
                return matches.iloc[0].to_dict()
            
            return None
            
        except Exception as e:
            logger.error(f"Error searching by section: {e}")
            return None


# Global instance - loaded once when the module is imported
_dataset_loader = None


def get_dataset_loader() -> IndianLawDatasetLoader:
    """
    Get the global dataset loader instance.
    Implements singleton pattern to ensure dataset is loaded only once.
    
    Returns:
        IndianLawDatasetLoader: The global dataset loader instance
    """
    global _dataset_loader
    
    if _dataset_loader is None:
        _dataset_loader = IndianLawDatasetLoader()
    
    return _dataset_loader
