#!/usr/bin/env python3
"""
ACN USA - QuickBooks to TRE Data Transfer Agent
Transfer financial data from QB quarterly appeals to TRE Appeal Cost Import template

Author: Data Transfer Agent
Contact: carlosgorricho@acnusa.org
Version: 1.0
Date: October 8, 2025
"""

import pandas as pd
import numpy as np
import argparse
import logging
import sys
from datetime import datetime
from pathlib import Path
import re

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('transfer.log'),
        logging.StreamHandler(sys.stdout)
    ]
)

class QBToTRETransfer:
    """Main class for handling QB to TRE data transfer"""
    
    def __init__(self, qb_file, tre_template, output_file, dry_run=False):
        self.qb_file = Path(qb_file)
        self.tre_template = Path(tre_template)
        self.output_file = Path(output_file)
        self.dry_run = dry_run
        
        # Transfer statistics
        self.stats = {
            'records_processed': 0,
            'total_amount': 0.0,
            'unique_appeals': 0,
            'categories': {},
            'unmapped_codes': [],
            'errors': []
        }
        
    def validate_files(self):
        """Validate that source and target files exist"""
        if not self.qb_file.exists():
            raise FileNotFoundError(f"QuickBooks file not found: {self.qb_file}")
        if not self.tre_template.exists():
            raise FileNotFoundError(f"TRE template file not found: {self.tre_template}")
        
        logging.info(f"Files validated successfully")
        logging.info(f"QB Source: {self.qb_file}")
        logging.info(f"TRE Template: {self.tre_template}")
        logging.info(f"Output Target: {self.output_file}")
        
    def load_qb_data(self):
        """Load and process QuickBooks data"""
        logging.info("Loading QuickBooks data...")
        
        # Load the QB export file
        df_qb = pd.read_excel(self.qb_file, sheet_name='Sheet1')
        logging.info(f"Loaded QB file with dimensions: {df_qb.shape}")
        
        # Identify Q-appeal columns with non-zero values
        q_columns = []
        for col in df_qb.columns:
            if isinstance(col, str) and col.startswith('Q'):
                # Check if column has non-zero values
                col_sum = pd.to_numeric(df_qb[col], errors='coerce').sum()
                if not pd.isna(col_sum) and col_sum != 0:
                    # Clean column name (remove extra descriptive text)
                    clean_name = re.match(r'Q\d+', col)
                    if clean_name:
                        q_columns.append(col)
        
        logging.info(f"Found {len(q_columns)} Q-appeal columns with data")
        
        # Extract account code information from columns 4-6
        account_info = []
        for i, row in df_qb.iterrows():
            account_code = None
            description = ""
            
            # Look for account codes in format XXX.XXX
            for col_idx in [4, 5, 6]:  # Columns with account information
                cell_val = df_qb.iloc[i, col_idx]
                if pd.notna(cell_val) and isinstance(cell_val, str):
                    # Extract account code pattern like 114.XXX
                    code_match = re.search(r'(\d{3}\.\d{3})', str(cell_val))
                    if code_match:
                        account_code = code_match.group(1)
                        description = str(cell_val)
                        break
            
            account_info.append({
                'row_idx': i,
                'account_code': account_code,
                'description': description
            })
        
        self.qb_data = df_qb
        self.q_columns = q_columns
        self.account_info = account_info
        
        return df_qb
    
    def map_expense_category(self, account_code):
        """Map QB account code to TRE expense category"""
        if not account_code:
            return "Other resources"
        
        try:
            # Convert to float for comparison
            code_num = float(account_code)
            
            if 114.001 <= code_num <= 114.340:
                return "Agency Costs"
            elif 114.420 <= code_num <= 114.440:
                return "Delivery Costs"
            elif 114.520 <= code_num <= 114.540:
                return "Production Costs"
            elif code_num >= 114.600:
                return "Agency Costs"
            else:
                return "Other resources"
                
        except (ValueError, TypeError):
            # Log unmapped code
            if account_code not in self.stats['unmapped_codes']:
                self.stats['unmapped_codes'].append(account_code)
            return "Other resources"
    
    def reshape_data(self):
        """Reshape QB data from wide to long format"""
        logging.info("Reshaping data from wide to long format...")
        
        transfer_records = []
        
        for col in self.q_columns:
            # Clean appeal ID
            appeal_id = re.match(r'Q\d+', col)
            if not appeal_id:
                continue
            appeal_id = appeal_id.group(0)
            
            # Process each row for this appeal
            for acc_info in self.account_info:
                if not acc_info['account_code']:
                    continue
                    
                row_idx = acc_info['row_idx']
                amount = self.qb_data.iloc[row_idx][col]
                
                # Convert to numeric and skip if zero or invalid
                try:
                    amount = pd.to_numeric(amount)
                    if pd.isna(amount) or amount == 0:
                        continue
                    amount = round(float(amount), 2)
                except (ValueError, TypeError):
                    continue
                
                # Map to TRE category
                tre_category = self.map_expense_category(acc_info['account_code'])
                
                # Create record
                record = {
                    'AppealID': appeal_id,
                    'APExpAmt': amount,
                    'APExpDate': datetime.now().strftime('%m/%d/%Y'),
                    'APExpExp': tre_category,
                    'APExpImpID': '',
                    'account_code': acc_info['account_code'],
                    'description': acc_info['description']
                }
                
                transfer_records.append(record)
        
        self.transfer_df = pd.DataFrame(transfer_records)
        
        # Update statistics
        self.stats['records_processed'] = len(self.transfer_df)
        self.stats['total_amount'] = self.transfer_df['APExpAmt'].sum()
        self.stats['unique_appeals'] = self.transfer_df['AppealID'].nunique()
        self.stats['categories'] = self.transfer_df['APExpExp'].value_counts().to_dict()
        
        logging.info(f"Reshaped data: {len(transfer_records)} records created")
        return self.transfer_df
    
    def load_tre_template(self):
        """Load TRE template structure"""
        logging.info("Loading TRE template...")
        
        df_template = pd.read_excel(self.tre_template)
        logging.info(f"Loaded TRE template with {len(df_template)} existing records")
        
        self.template_df = df_template
        return df_template
    
    def merge_and_save(self):
        """Merge new data with template and save output"""
        if self.dry_run:
            logging.info("DRY RUN: Skipping file write operation")
            return
            
        logging.info("Merging data with template and saving...")
        
        # Prepare transfer data with correct column order
        tre_columns = ['APExpAmt', 'AppealID', 'APExpBud', 'APExpCom', 
                      'APExpDate', 'APExpExp', 'APExpImpID', 'PackageID']
        
        # Add missing columns to transfer data
        for col in tre_columns:
            if col not in self.transfer_df.columns:
                self.transfer_df[col] = np.nan
        
        # Fill required defaults
        self.transfer_df['APExpBud'] = 0.0
        self.transfer_df['APExpCom'] = np.nan
        self.transfer_df['PackageID'] = np.nan
        
        # Reorder columns to match template
        transfer_formatted = self.transfer_df[tre_columns].copy()
        
        # Merge with existing template
        final_df = pd.concat([self.template_df, transfer_formatted], 
                           ignore_index=True)
        
        # Save to output file
        with pd.ExcelWriter(self.output_file, engine='openpyxl') as writer:
            final_df.to_excel(writer, sheet_name='TRE Appeal Cost Import NEW TEMP', 
                             index=False)
        
        logging.info(f"Data saved to: {self.output_file}")
        logging.info(f"Total records in output: {len(final_df)}")
    
    def generate_report(self):
        """Generate summary report"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        report_file = f"reports/transfer_summary_{timestamp}.txt"
        
        report_content = f"""
ACN USA - QB to TRE Data Transfer Report
=======================================
Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
Transfer Mode: {'DRY RUN' if self.dry_run else 'LIVE'}

SOURCE FILES:
QB File: {self.qb_file}
TRE Template: {self.tre_template}
Output File: {self.output_file}

TRANSFER STATISTICS:
Total Records Processed: {self.stats['records_processed']:,}
Total Amount Transferred: ${self.stats['total_amount']:,.2f}
Unique Q-Appeals: {self.stats['unique_appeals']}

EXPENSE CATEGORY BREAKDOWN:
"""
        for category, count in self.stats['categories'].items():
            amount = self.transfer_df[self.transfer_df['APExpExp'] == category]['APExpAmt'].sum()
            report_content += f"  {category}: {count} records, ${amount:,.2f}\n"
        
        if self.stats['unmapped_codes']:
            report_content += f"\nUNMAPPED ACCOUNT CODES:\n"
            for code in self.stats['unmapped_codes']:
                report_content += f"  {code}\n"
        
        # Appeal breakdown
        appeal_summary = self.transfer_df.groupby('AppealID').agg({
            'APExpAmt': ['count', 'sum']
        }).round(2)
        
        report_content += f"\nAPPEAL BREAKDOWN (Top 10):\n"
        for appeal_id in appeal_summary.head(10).index:
            count = appeal_summary.loc[appeal_id, ('APExpAmt', 'count')]
            total = appeal_summary.loc[appeal_id, ('APExpAmt', 'sum')]
            report_content += f"  {appeal_id}: {count} records, ${total:,.2f}\n"
        
        # Save report
        Path("reports").mkdir(exist_ok=True)
        with open(report_file, 'w') as f:
            f.write(report_content)
        
        # Also print to console
        print(report_content)
        logging.info(f"Report saved to: {report_file}")
        
        return report_file
    
    def quality_check(self):
        """Perform quality checks on the data"""
        logging.info("Performing quality checks...")
        
        # Check for negative amounts
        negative_amounts = self.transfer_df[self.transfer_df['APExpAmt'] < 0]
        if len(negative_amounts) > 0:
            self.stats['errors'].append(f"Found {len(negative_amounts)} negative amounts")
        
        # Check for non-Q appeals
        non_q_appeals = self.transfer_df[~self.transfer_df['AppealID'].str.startswith('Q')]
        if len(non_q_appeals) > 0:
            self.stats['errors'].append(f"Found {len(non_q_appeals)} non-Q appeals")
        
        # Check for invalid expense categories
        valid_categories = ['Production Costs', 'Delivery Costs', 'Agency Costs', 
                          'Rent of Addresses Costs', 'Other resources', 'package cost']
        invalid_categories = self.transfer_df[~self.transfer_df['APExpExp'].isin(valid_categories)]
        if len(invalid_categories) > 0:
            self.stats['errors'].append(f"Found {len(invalid_categories)} invalid expense categories")
        
        if self.stats['errors']:
            logging.warning("Quality check issues found:")
            for error in self.stats['errors']:
                logging.warning(f"  - {error}")
        else:
            logging.info("Quality checks passed successfully")
    
    def run_transfer(self):
        """Execute the complete data transfer process"""
        try:
            logging.info("=== Starting QB to TRE Data Transfer ===")
            
            # Step 1: Validate files
            self.validate_files()
            
            # Step 2: Load QB data
            self.load_qb_data()
            
            # Step 3: Reshape data
            self.reshape_data()
            
            # Step 4: Load TRE template
            self.load_tre_template()
            
            # Step 5: Quality check
            self.quality_check()
            
            # Step 6: Merge and save
            self.merge_and_save()
            
            # Step 7: Generate report
            self.generate_report()
            
            logging.info("=== Data Transfer Completed Successfully ===")
            return True
            
        except Exception as e:
            logging.error(f"Transfer failed: {str(e)}")
            raise


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(description='Transfer QB appeal costs to TRE format')
    parser.add_argument('--qb-file', 
                       default='data/original/QB all Q appeals.xlsx',
                       help='Path to QB export file')
    parser.add_argument('--tre-template',
                       default='data/original/TRE Appeal Cost Import NEW TEMPLATE.xlsx',
                       help='Path to TRE template file')
    parser.add_argument('--output',
                       default='data/working/TRE Appeal Cost Import UPDATED.xlsx',
                       help='Path to output file')
    parser.add_argument('--dry-run', action='store_true',
                       help='Run without saving output file')
    
    args = parser.parse_args()
    
    # Create transfer instance and run
    transfer = QBToTRETransfer(
        qb_file=args.qb_file,
        tre_template=args.tre_template, 
        output_file=args.output,
        dry_run=args.dry_run
    )
    
    success = transfer.run_transfer()
    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()