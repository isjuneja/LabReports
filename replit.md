# Medical Lab Report Analyzer

## Overview

A Flask-based web application that analyzes medical laboratory reports using Google's Gemini AI. The system extracts structured data from uploaded images (PNG, JPG, JPEG) and PDF files containing lab reports, providing detailed analysis of test results, reference ranges, and abnormal values. The application features a responsive web interface for file uploads and displays comprehensive analysis results with confidence scoring.

## User Preferences

Preferred communication style: Simple, everyday language.

## System Architecture

### Frontend Architecture
- **Template Engine**: Jinja2 templates with Bootstrap 5 for responsive UI
- **File Upload Interface**: Drag-and-drop file upload with preview functionality
- **Results Display**: Interactive dashboard showing test results, statistics, and abnormal value highlighting
- **Client-side Validation**: File type and size validation before upload

### Backend Architecture
- **Framework**: Flask with Blueprint-based route organization and MVC architecture
- **Application Factory Pattern**: Used for clean app initialization and configuration management
- **Modular Design**: Separated concerns with dedicated modules for data extraction and AI analysis
- **File Processing**: Handles both image files and PDF documents with robust error handling
- **Security**: Server-side session storage for sensitive medical data with automatic cleanup

### Data Processing Pipeline
- **Image Processing**: Direct analysis using Gemini AI for image-based lab reports
- **PDF Processing**: Text extraction using PyPDF2 followed by AI analysis
- **Structured Output**: Pydantic models ensure consistent data structure for lab test results
- **Confidence Scoring**: Each extracted value includes a confidence score for reliability assessment

### AI Integration
- **Gemini AI**: Primary analysis engine for extracting structured data from unstructured reports
- **Structured Extraction**: Uses Pydantic models to define expected output format
- **Error Handling**: Comprehensive exception handling for API failures and processing errors

### Configuration Management
- **Environment-based Config**: Separate development and production configurations
- **Security**: Environment variables for sensitive data like API keys
- **File Validation**: Strict MIME type and extension validation for security

### Session Management
- **Server-Side Storage**: Secure storage of sensitive medical data in temporary files
- **Session IDs**: Only opaque session identifiers stored in client cookies
- **Automatic Expiration**: Sessions expire after 24 hours with cleanup functionality
- **Privacy Compliance**: No sensitive medical data stored in client-side cookies

## External Dependencies

### AI Services
- **Google Gemini AI**: Core analysis engine requiring GEMINI_API_KEY environment variable
- **Google GenAI Client**: Python client library for Gemini API integration

### File Processing
- **PyPDF2**: PDF text extraction and processing
- **Werkzeug**: Secure filename handling and file upload utilities

### Web Framework
- **Flask**: Core web framework with Blueprint support
- **Jinja2**: Template rendering engine

### Frontend Libraries
- **Bootstrap 5**: CSS framework via CDN
- **Font Awesome 6**: Icon library via CDN

### Data Validation
- **Pydantic**: Data validation and serialization for structured output
- **Python Type Hints**: Enhanced type safety throughout the codebase

### Development Tools
- **Python Logging**: Comprehensive logging throughout the application
- **Environment Variables**: Configuration management for different deployment environments