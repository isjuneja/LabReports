import json
import os
import logging
from typing import Dict, Any, Optional
import PyPDF2
import io
from .gemini_analyzer import GeminiAnalyzer


class LabDataExtractor:
    def __init__(self):
        self.gemini_analyzer = GeminiAnalyzer()
        
        # Setup logging
        logging.basicConfig(level=logging.INFO)
        self.logger = logging.getLogger(__name__)

    def extract_from_image(self, image_bytes: bytes, mime_type: str) -> Dict[str, Any]:
        """
        Extract lab data from an image file
        """
        try:
            self.logger.info(f"Processing image of type: {mime_type}")
            
            # Use Gemini to analyze the image directly
            results = self.gemini_analyzer.analyze_lab_report_image(image_bytes, mime_type)
            
            # Add metadata
            results['extraction_metadata'] = {
                'source_type': 'image',
                'mime_type': mime_type,
                'processing_method': 'direct_image_analysis'
            }
            
            return results
            
        except Exception as e:
            self.logger.error(f"Error processing image: {e}")
            raise Exception(f"Failed to process image: {str(e)}")

    def extract_from_pdf(self, pdf_bytes: bytes) -> Dict[str, Any]:
        """
        Extract lab data from a PDF file
        """
        try:
            self.logger.info("Processing PDF file")
            
            # Extract text from PDF
            text_content = self._extract_text_from_pdf(pdf_bytes)
            
            if not text_content.strip():
                raise ValueError("No text content found in PDF")
            
            # Use Gemini to analyze the extracted text
            results = self.gemini_analyzer.analyze_lab_report_text(text_content)
            
            # Add metadata
            results['extraction_metadata'] = {
                'source_type': 'pdf',
                'processing_method': 'text_extraction_then_analysis',
                'extracted_text_length': len(text_content)
            }
            
            return results
            
        except Exception as e:
            self.logger.error(f"Error processing PDF: {e}")
            raise Exception(f"Failed to process PDF: {str(e)}")

    def _extract_text_from_pdf(self, pdf_bytes: bytes) -> str:
        """
        Extract text content from PDF bytes
        """
        try:
            # Create a PDF reader object
            pdf_file = io.BytesIO(pdf_bytes)
            pdf_reader = PyPDF2.PdfReader(pdf_file)
            
            # Extract text from all pages
            text_content = ""
            for page_num in range(len(pdf_reader.pages)):
                page = pdf_reader.pages[page_num]
                page_text = page.extract_text() or ""  # Handle None returns
                text_content += page_text + "\n"
            
            return text_content
            
        except Exception as e:
            self.logger.error(f"Error extracting text from PDF: {e}")
            # If PDF text extraction fails, we could try OCR as fallback
            raise Exception(f"Failed to extract text from PDF: {str(e)}")

    def save_results_to_json(self, results: Dict[str, Any], output_path: str) -> None:
        """
        Save extraction results to a JSON file
        """
        try:
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(results, f, indent=2, ensure_ascii=False)
            
            self.logger.info(f"Results saved to: {output_path}")
            
        except Exception as e:
            self.logger.error(f"Error saving results to JSON: {e}")
            raise Exception(f"Failed to save results: {str(e)}")

    def validate_results(self, results: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate and provide quality metrics for extraction results
        """
        validation_report = {
            'is_valid': True,
            'warnings': [],
            'statistics': {},
            'quality_score': 0.0
        }
        
        try:
            # Check if we have lab tests
            lab_tests = results.get('lab_tests', [])
            if not lab_tests:
                validation_report['warnings'].append("No lab tests extracted")
                validation_report['is_valid'] = False
            
            # Statistics
            validation_report['statistics'] = {
                'total_tests': len(lab_tests),
                'tests_with_values': len([t for t in lab_tests if t.get('value')]),
                'tests_with_units': len([t for t in lab_tests if t.get('unit')]),
                'tests_with_reference_ranges': len([t for t in lab_tests if t.get('reference_range')]),
                'abnormal_tests': len([t for t in lab_tests if t.get('status') in ['high', 'low', 'abnormal']])
            }
            
            # Calculate quality score
            if lab_tests:
                completeness_score = (
                    validation_report['statistics']['tests_with_values'] +
                    validation_report['statistics']['tests_with_units'] +
                    validation_report['statistics']['tests_with_reference_ranges']
                ) / (3 * len(lab_tests))
                
                confidence_scores = [t.get('confidence', 0) for t in lab_tests]
                avg_confidence = sum(confidence_scores) / len(confidence_scores) if confidence_scores else 0
                
                validation_report['quality_score'] = (completeness_score + avg_confidence) / 2
            
            # Check for common issues
            for test in lab_tests:
                if not test.get('test_name'):
                    validation_report['warnings'].append("Found test without name")
                if not test.get('value'):
                    validation_report['warnings'].append(f"Test '{test.get('test_name')}' missing value")
                if test.get('confidence', 0) < 0.5:
                    validation_report['warnings'].append(f"Low confidence for test '{test.get('test_name')}'")
            
            return validation_report
            
        except Exception as e:
            validation_report['is_valid'] = False
            validation_report['warnings'].append(f"Validation error: {str(e)}")
            return validation_report
