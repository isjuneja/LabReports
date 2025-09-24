import streamlit as st
import json
import os
import base64
from PIL import Image
import io
from lab_data_extractor import LabDataExtractor

# Configure page
st.set_page_config(
    page_title="Medical Lab Report Analyzer",
    page_icon="🧪",
    layout="wide"
)

# Initialize the lab data extractor
@st.cache_resource
def get_extractor():
    return LabDataExtractor()

def main():
    st.title("🧪 Medical Lab Report Analyzer")
    st.markdown("Upload your lab report images or PDFs to extract structured data using AI")
    
    # Sidebar for instructions
    with st.sidebar:
        st.header("📋 Instructions")
        st.markdown("""
        1. **Upload** your lab report (JPG, PNG, PDF)
        2. **Analyze** the report with AI
        3. **Preview** extracted data
        4. **Download** JSON results
        
        **Supported Reports:**
        - Complete Blood Count (CBC)
        - Biochemical Profiles
        - Renal Function Tests
        - Liver Function Tests
        - And more...
        """)
        
        st.header("🔧 Settings")
        confidence_threshold = st.slider(
            "Confidence Threshold", 
            min_value=0.1, 
            max_value=1.0, 
            value=0.7,
            help="Minimum confidence for extracted values"
        )

    # Main content area
    col1, col2 = st.columns([1, 1])
    
    with col1:
        st.header("📤 Upload Lab Report")
        
        # File uploader
        uploaded_file = st.file_uploader(
            "Choose a lab report file",
            type=['jpg', 'jpeg', 'png', 'pdf'],
            help="Upload images or PDF files of your lab reports"
        )
        
        if uploaded_file is not None:
            # Display file info
            st.success(f"✅ File uploaded: {uploaded_file.name}")
            st.info(f"File size: {len(uploaded_file.getvalue())} bytes")
            
            # Show preview for images
            if uploaded_file.type.startswith('image/'):
                image = Image.open(uploaded_file)
                st.image(image, caption="Uploaded Lab Report", use_column_width=True)
            
            # Analysis button
            if st.button("🔍 Analyze Report", type="primary"):
                with st.spinner("Analyzing lab report with AI..."):
                    try:
                        extractor = get_extractor()
                        
                        # Process the file
                        if uploaded_file.type.startswith('image/'):
                            # Handle image files
                            image_bytes = uploaded_file.getvalue()
                            results = extractor.extract_from_image(image_bytes, uploaded_file.type)
                        else:
                            # Handle PDF files
                            pdf_bytes = uploaded_file.getvalue()
                            results = extractor.extract_from_pdf(pdf_bytes)
                        
                        # Store results in session state
                        st.session_state.analysis_results = results
                        st.session_state.file_name = uploaded_file.name
                        
                        st.success("✅ Analysis completed!")
                        st.rerun()
                        
                    except Exception as e:
                        st.error(f"❌ Analysis failed: {str(e)}")
                        st.error("Please check your API key and try again.")
    
    with col2:
        st.header("📊 Analysis Results")
        
        if 'analysis_results' in st.session_state:
            results = st.session_state.analysis_results
            
            # Summary statistics
            if results.get('lab_tests'):
                st.metric("Tests Extracted", len(results['lab_tests']))
                
                # Show confidence stats
                confidences = [test.get('confidence', 0) for test in results['lab_tests']]
                if confidences:
                    avg_confidence = sum(confidences) / len(confidences)
                    st.metric("Average Confidence", f"{avg_confidence:.2%}")
            
            # Preview extracted data
            st.subheader("🔍 Data Preview")
            
            if results.get('report_info'):
                with st.expander("📋 Report Information", expanded=True):
                    info = results['report_info']
                    col_a, col_b = st.columns(2)
                    with col_a:
                        st.write(f"**Report Type:** {info.get('report_type', 'Unknown')}")
                        st.write(f"**Lab Name:** {info.get('lab_name', 'Not specified')}")
                    with col_b:
                        st.write(f"**Patient ID:** {info.get('patient_id', 'Not specified')}")
                        st.write(f"**Date:** {info.get('date', 'Not specified')}")
            
            if results.get('lab_tests'):
                with st.expander("🧪 Lab Test Results", expanded=True):
                    # Filter by confidence if needed
                    filtered_tests = [
                        test for test in results['lab_tests'] 
                        if test.get('confidence', 1.0) >= confidence_threshold
                    ]
                    
                    if filtered_tests:
                        # Create a table view
                        test_data = []
                        for test in filtered_tests:
                            test_data.append({
                                'Test Name': test.get('test_name', ''),
                                'Value': test.get('value', ''),
                                'Unit': test.get('unit', ''),
                                'Reference Range': test.get('reference_range', ''),
                                'Status': test.get('status', ''),
                                'Confidence': f"{test.get('confidence', 1.0):.1%}"
                            })
                        
                        st.dataframe(test_data, use_container_width=True)
                        
                        # Highlight abnormal values
                        abnormal_tests = [test for test in filtered_tests if test.get('status') == 'abnormal']
                        if abnormal_tests:
                            st.warning(f"⚠️ {len(abnormal_tests)} test(s) with abnormal values detected")
                    else:
                        st.warning(f"No tests meet the confidence threshold of {confidence_threshold:.1%}")
            
            # Download section
            st.subheader("💾 Download Results")
            
            col_download1, col_download2 = st.columns(2)
            
            with col_download1:
                # JSON download
                json_str = json.dumps(results, indent=2, ensure_ascii=False)
                st.download_button(
                    label="📥 Download JSON",
                    data=json_str,
                    file_name=f"{st.session_state.file_name}_analysis.json",
                    mime="application/json",
                    type="primary"
                )
            
            with col_download2:
                # CSV download for lab tests
                if results.get('lab_tests'):
                    csv_data = "Test Name,Value,Unit,Reference Range,Status,Confidence\n"
                    for test in results['lab_tests']:
                        csv_data += f"{test.get('test_name', '')},"
                        csv_data += f"{test.get('value', '')},"
                        csv_data += f"{test.get('unit', '')},"
                        csv_data += f"{test.get('reference_range', '')},"
                        csv_data += f"{test.get('status', '')},"
                        csv_data += f"{test.get('confidence', 1.0):.3f}\n"
                    
                    st.download_button(
                        label="📥 Download CSV",
                        data=csv_data,
                        file_name=f"{st.session_state.file_name}_analysis.csv",
                        mime="text/csv"
                    )
        else:
            st.info("👆 Upload and analyze a lab report to see results here")
            
            # Show example of what the output looks like
            with st.expander("👁️ Example Output Structure"):
                example = {
                    "report_info": {
                        "report_type": "Complete Blood Count (CBC)",
                        "lab_name": "Example Lab",
                        "patient_id": "12345",
                        "date": "2025-09-24"
                    },
                    "lab_tests": [
                        {
                            "test_name": "Hemoglobin",
                            "value": "13.4",
                            "unit": "g/dL",
                            "reference_range": "(13.0-17.0)",
                            "status": "normal",
                            "confidence": 0.95
                        }
                    ]
                }
                st.json(example)

if __name__ == "__main__":
    main()
