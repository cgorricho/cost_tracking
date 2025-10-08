# ACN USA - Data Transfer Standard
## QuickBooks to The Raisers Edge (TRE) Appeal Cost Integration

**Version**: 1.0  
**Date**: October 8, 2025  
**Author**: Data Transfer Agent  
**Contact**: carlosgorricho@acnusa.org  

---

## Executive Summary

This document establishes the standardized methodology for transferring financial data from QuickBooks quarterly appeal reports to The Raisers Edge (TRE) Appeal Cost Import template. The system ensures accurate mapping of expense categories and maintains data integrity throughout the transfer process.

---

## 1. Source and Target Systems

### 1.1 Source System: QuickBooks Desktop Export
- **File**: `QB all Q appeals.xlsx`
- **Format**: Excel workbook with quarterly appeal financial data
- **Structure**: Wide format with Q-appeals as columns, expense accounts as rows
- **Time Range**: 2010-2025 quarterly appeals (Q1001 through Q25xx)

### 1.2 Target System: The Raisers Edge (TRE)
- **File**: `TRE Appeal Cost Import NEW TEMPLATE.xlsx`
- **Format**: TRE-compatible Excel import template
- **Structure**: Long format with standardized expense categories
- **Purpose**: Bidirectional import/export for TRE appeal cost tracking

---

## 2. Appeal Classification System

### 2.1 Appeal ID Prefixes and Categories
Appeals are classified by their leading letter(s):

| Prefix | Category | Description |
|--------|----------|-------------|
| **C** | Magazine | Magazine-related campaigns |
| **M** | Mirror | Mirror publication campaigns |
| **R** | Renewal | Donor renewal campaigns |
| **RG** | Recurring Gifts | Recurring gift programs |
| **RTX** | Tax Receipts | Tax receipt processing |
| **O** | Other | Miscellaneous campaigns |
| **Q** | Acquisitions | Donor acquisition campaigns |
| **N** | Newsletter | Newsletter campaigns |
| **ACK** | Acknowledgement | Donor acknowledgement campaigns |
| **EV** | Events | Event-related campaigns |
| **G** | Google | Google advertising campaigns |
| **FB** | Facebook | Facebook advertising campaigns |

### 2.2 Appeal ID Format
- **Pattern**: `[PREFIX][YEAR][SEQUENCE][-VARIANT]`
- **Examples**: 
  - `Q2508` (Acquisition, 2025, sequence 08)
  - `C2401` (Magazine, 2024, sequence 01)
  - `M0301-0` (Mirror, 2003, sequence 01, variant 0)

---

## 3. TRE Template Structure

### 3.1 Required TRE Fields
| Field | Type | Description | Data Source |
|-------|------|-------------|-------------|
| **APExpAmt** | Currency | Total cost in USD | QB financial data |
| **AppealID** | Text | Appeal identifier | QB column headers |
| **APExpBud** | Currency | Budget amount (optional) | Not transferred |
| **APExpCom** | Text | Comments (optional) | Not transferred |
| **APExpDate** | Date | Cost entry/update date | System timestamp |
| **APExpExp** | Text | Expense category | Mapped from QB accounts |
| **APExpImpID** | Text | TRE import ID | Blank for new entries |
| **PackageID** | Text | Package identifier (optional) | Not transferred |

### 3.2 TRE Expense Categories
The system recognizes these standardized expense categories:

1. **Production Costs** - Creative development, printing, manufacturing
2. **Delivery Costs** - Postage, shipping, distribution
3. **Agency Costs** - External agency fees, creative services
4. **Rent of Addresses Costs** - List rental, data services
5. **Other resources** - Miscellaneous expenses
6. **package cost** - Package-specific costs

---

## 4. QuickBooks Account Code Mapping

### 4.1 Account Code to TRE Category Mapping
The mapping function translates QB account codes to TRE expense categories:

```
114.001 - 114.340  →  Agency Costs
114.420 - 114.440  →  Delivery Costs  
114.520 - 114.540  →  Production Costs
114.600+           →  Agency Costs
All other codes    →  Other resources
```

### 4.2 Specific Account Examples
| QB Account | Description | TRE Category |
|------------|-------------|--------------|
| 114.001 | Acknowledgement Production | Agency Costs |
| 114.340 | Mass Cards | Agency Costs |
| 114.420 | Postage Acquisition | Delivery Costs |
| 114.440 | Postage Renewals | Delivery Costs |
| 114.520 | Print & Production Evangelization | Production Costs |
| 114.540 | Print & Production Acquisition | Production Costs |
| 114.610 | Creative Services Public Awareness | Agency Costs |
| 113.702 | Travel | Other resources |

---

## 5. Data Transfer Process

### 5.1 Pre-Processing Steps
1. **File Validation**: Verify both source and target files exist and are accessible
2. **Backup Creation**: Create timestamped backups of original files
3. **Environment Setup**: Ensure Python environment with pandas and openpyxl

### 5.2 Data Extraction Process
1. **Load QB Data**: Read `Sheet1` from QB export file
2. **Identify Q-Appeals**: Extract columns starting with "Q" containing non-zero values
3. **Extract Account Structure**: Parse account codes from row labels (columns 4-6)
4. **Filter Data**: Remove rows/columns with zero or null values

### 5.3 Data Transformation Process
1. **Reshape Data**: Convert wide format (Q-appeals as columns) to long format
2. **Map Categories**: Apply account code to TRE category mapping
3. **Format Dates**: Set `APExpDate` to current date in MM/DD/YYYY format
4. **Validate Amounts**: Ensure all amounts are positive numbers, rounded to 2 decimals
5. **Clean Appeal IDs**: Remove extra descriptive text, preserve core Q-codes

### 5.4 Data Loading Process
1. **Load TRE Template**: Read existing template structure
2. **Merge Data**: Append new records to template, preserving existing entries
3. **Validate Structure**: Ensure all required columns are present with correct data types
4. **Write Output**: Save to new Excel file preserving original formatting

---

## 6. Quality Assurance Standards

### 6.1 Data Validation Rules
- **Amount Validation**: All `APExpAmt` values must be positive, non-zero numbers
- **Appeal ID Validation**: All Appeal IDs must start with valid prefixes (Q, C, M, etc.)
- **Category Validation**: All expense categories must match TRE standards
- **Date Validation**: All dates must be in valid MM/DD/YYYY format

### 6.2 Reconciliation Checks
- **Total Validation**: Sum of transferred amounts should match QB report totals
- **Record Count**: Number of Q-appeals transferred should match non-zero columns
- **Category Distribution**: Expense category distribution should be reasonable
- **Missing Data**: Flag any QB accounts that couldn't be mapped to TRE categories

### 6.3 Error Handling
- **Missing Files**: Graceful error with clear file path information
- **Invalid Data**: Skip invalid records with detailed logging
- **Mapping Failures**: Log unmapped account codes for manual review
- **File Corruption**: Validate Excel file integrity before processing

---

## 7. Output Standards

### 7.1 File Naming Convention
- **Working File**: `TRE Appeal Cost Import UPDATED.xlsx`
- **Backup Files**: `TRE Appeal Cost Import BACKUP_YYYYMMDD_HHMMSS.xlsx`
- **Report Files**: `transfer_summary_YYYYMMDD_HHMMSS.txt`

### 7.2 Summary Report Content
The transfer process generates a comprehensive report including:

1. **Transfer Statistics**
   - Total records processed
   - Total amount transferred
   - Number of unique appeals
   - Processing timestamp

2. **Category Breakdown**
   - Count and amount by TRE expense category
   - Count and amount by appeal type (Q, C, M, etc.)

3. **Data Quality Metrics**
   - Number of records skipped
   - Unmapped account codes
   - Data validation warnings

4. **Reconciliation Summary**
   - QB source totals vs. TRE target totals
   - Variance analysis and explanations

---

## 8. Implementation Requirements

### 8.1 Technical Requirements
- **Python 3.8+** with pandas and openpyxl libraries
- **Excel Compatibility**: Support for .xlsx format with preserved formatting
- **Memory Management**: Efficient handling of large datasets (500+ appeals)
- **Error Logging**: Comprehensive logging with different severity levels

### 8.2 Process Requirements
- **Version Control**: All changes tracked in git repository
- **Documentation**: Inline code documentation and user guide
- **Testing**: Unit tests for mapping functions and data validation
- **Backup Strategy**: Automatic backup before any data modification

### 8.3 Security Requirements
- **Data Protection**: No sensitive data exposure in logs or temporary files
- **File Integrity**: Checksums or validation to ensure file completeness
- **Access Control**: Appropriate file permissions for financial data

---

## 9. Maintenance and Updates

### 9.1 Regular Maintenance
- **Monthly**: Review unmapped account codes and update mapping rules
- **Quarterly**: Validate expense category distributions and update as needed
- **Annually**: Review and update appeal classification system

### 9.2 Change Management
- **Mapping Updates**: Document all changes to account code mappings
- **Category Changes**: Coordinate TRE expense category changes with stakeholders
- **Version Control**: Use semantic versioning for standard updates

### 9.3 Performance Monitoring
- **Processing Time**: Monitor and optimize for large file processing
- **Memory Usage**: Track memory consumption for scalability planning
- **Error Rates**: Monitor and reduce data validation error rates

---

## 10. Contact and Support

**Primary Contact**: Carlos Gorricho  
**Email**: carlosgorricho@acnusa.org  
**Phone**: +1 (470) 513-9430  

**Documentation Location**: `/home/cgorricho/apps/cost_tracking/`  
**Repository**: TBD (to be created if needed)  

---

*This document serves as the authoritative standard for QB to TRE data transfer processes. All implementations must conform to these specifications to ensure data consistency and organizational compliance.*