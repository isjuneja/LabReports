import json
import logging
import os
from typing import Dict, Any, List, Optional

from google import genai
from google.genai import types
from pydantic import BaseModel


class LabTest(BaseModel):
    test_name: str
    value: str
    unit: str
    reference_range: str
    status: str  # normal, high, low, abnormal
    confidence: float


class ReportInfo(BaseModel):
    report_type: str
    lab_name: Optional[str] = None
    patient_id: Optional[str] = None
    date: Optional[str] = None
    comments: Optional[str] = None


class LabReportAnalysis(BaseModel):
    report_info: ReportInfo
    lab_tests: List[LabTest]


class GeminiAnalyzer:
    def __init__(self):
        # Get API key from environment variable
        api_key = os.getenv("GEMINI_API_KEY", "")
        if not api_key:
            raise ValueError("GEMINI_API_KEY environment variable is not set")
        
        self.client = genai.Client(api_key=api_key)
        
        # Setup logging
        logging.basicConfig(level=logging.INFO)
        self.logger = logging.getLogger(__name__)

    def analyze_lab_report_image(self, image_bytes: bytes, mime_type: str) -> Dict[str, Any]:
        """
        Analyze a lab report image and extract structured data
        """
        try:
            system_prompt = """
            You are a medical data extraction expert specializing in laboratory reports.
            
            Analyze the uploaded medical laboratory report image and extract ALL visible test results.
            
            For each test, extract:
            1. Test name (exactly as written)
            2. Numerical value (preserve original format)
            3. Unit of measurement 
            4. Reference range (normal values in parentheses or range format)
            5. Status (normal/high/low/abnormal based on reference range)
            6. Confidence level (0.0-1.0) for extraction accuracy
            
            Also extract report metadata:
            - Report type (e.g., "Complete Blood Count", "Renal Biochemical Profile")
            - Lab name/facility
            - Patient ID (if visible)
            - Date of test
            - Any clinical comments
            
            Be extremely precise with numerical values and units. If a value appears abnormal
            compared to the reference range, mark status appropriately.
            
            Return structured JSON matching the expected schema.
            """
            
            response = self.client.models.generate_content(
                model="gemini-2.5-pro",
                contents=[
                    types.Part.from_bytes(
                        data=image_bytes,
                        mime_type=mime_type,
                    ),
                    system_prompt
                ],
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=LabReportAnalysis,
                ),
            )
            
            if not response.text:
                raise ValueError("Empty response from Gemini API")
            
            # Parse the JSON response
            raw_json = response.text
            self.logger.info(f"Raw Gemini response: {raw_json[:500]}...")
            
            parsed_data = json.loads(raw_json)
            
            # Validate and clean the data
            return self._validate_and_clean_data(parsed_data)
            
        except Exception as e:
            self.logger.error(f"Error analyzing lab report image: {e}")
            raise Exception(f"Failed to analyze lab report: {str(e)}")

    def analyze_lab_report_text(self, text: str) -> Dict[str, Any]:
        """
        Analyze extracted text from a lab report and extract structured data
        """
        try:
            system_prompt = """
            You are a medical data extraction expert specializing in laboratory reports.
            
            Analyze the provided medical laboratory report text and extract ALL test results.
            
            For each test, extract:
            1. Test name (exactly as written)
            2. Numerical value (preserve original format)
            3. Unit of measurement 
            4. Reference range (normal values in parentheses or range format)
            5. Status (normal/high/low/abnormal based on reference range)
            6. Confidence level (0.0-1.0) for extraction accuracy
            
            Also extract report metadata:
            - Report type (e.g., "Complete Blood Count", "Renal Biochemical Profile")
            - Lab name/facility
            - Patient ID (if visible)
            - Date of test
            - Any clinical comments
            
            Be extremely precise with numerical values and units. If a value appears abnormal
            compared to the reference range, mark status appropriately.
            
            Return structured JSON matching the expected schema.
            """
            
            response = self.client.models.generate_content(
                model="gemini-2.5-pro",
                contents=[
                    types.Content(role="user", parts=[types.Part(text=f"{system_prompt}\n\nLab Report Text:\n{text}")])
                ],
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=LabReportAnalysis,
                ),
            )
            
            if not response.text:
                raise ValueError("Empty response from Gemini API")
            
            # Parse the JSON response
            raw_json = response.text
            self.logger.info(f"Raw Gemini response: {raw_json[:500]}...")
            
            parsed_data = json.loads(raw_json)
            
            # Validate and clean the data
            return self._validate_and_clean_data(parsed_data)
            
        except Exception as e:
            self.logger.error(f"Error analyzing lab report text: {e}")
            raise Exception(f"Failed to analyze lab report: {str(e)}")

    def _validate_and_clean_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate and clean the extracted data
        """
        # Ensure required fields exist
        if 'report_info' not in data:
            data['report_info'] = {}
        
        if 'lab_tests' not in data:
            data['lab_tests'] = []
        
        # Clean up lab tests data
        cleaned_tests = []
        for test in data.get('lab_tests', []):
            cleaned_test = {
                'test_name': str(test.get('test_name', '')).strip(),
                'value': str(test.get('value', '')).strip(),
                'unit': str(test.get('unit', '')).strip(),
                'reference_range': str(test.get('reference_range', '')).strip(),
                'status': str(test.get('status', 'unknown')).lower().strip(),
                'confidence': float(test.get('confidence', 0.8))
            }
            
            # Only include tests with meaningful data
            if cleaned_test['test_name'] and cleaned_test['value']:
                cleaned_tests.append(cleaned_test)
        
        data['lab_tests'] = cleaned_tests
        
        # Clean report info
        report_info = data.get('report_info', {})
        cleaned_report_info = {
            'report_type': str(report_info.get('report_type', 'Unknown')).strip(),
            'lab_name': str(report_info.get('lab_name', '')).strip() or None,
            'patient_id': str(report_info.get('patient_id', '')).strip() or None,
            'date': str(report_info.get('date', '')).strip() or None,
            'comments': str(report_info.get('comments', '')).strip() or None
        }
        
        data['report_info'] = cleaned_report_info
        
        return data

    def extract_text_from_image(self, image_bytes: bytes, mime_type: str) -> str:
        """
        Extract text from an image using Gemini's vision capabilities
        """
        try:
            response = self.client.models.generate_content(
                model="gemini-2.5-pro",
                contents=[
                    types.Part.from_bytes(
                        data=image_bytes,
                        mime_type=mime_type,
                    ),
                    "Extract all text from this medical laboratory report image. "
                    "Preserve the exact formatting, numbers, and structure as much as possible."
                ],
            )
            
            return response.text if response.text else ""
            
        except Exception as e:
            self.logger.error(f"Error extracting text from image: {e}")
            raise Exception(f"Failed to extract text from image: {str(e)}")
