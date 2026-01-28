"""
Export & Share - Export scan results in multiple formats
"""
import json
import csv
from io import StringIO, BytesIO
from typing import Dict, Any, List
from datetime import datetime
from loguru import logger

class ExportHandler:
    """Handle export of scan results in various formats"""
    
    @staticmethod
    def to_json(results: Dict[str, Any], pretty: bool = True) -> str:
        """Export to JSON format"""
        try:
            if pretty:
                return json.dumps(results, indent=2, default=str)
            return json.dumps(results, default=str)
        except Exception as e:
            logger.error(f"JSON export error: {e}")
            return "{}"
    
    @staticmethod
    def to_csv(results: Dict[str, Any]) -> str:
        """Export to CSV format"""
        try:
            output = StringIO()
            
            # Flatten nested results
            flat_data = ExportHandler._flatten_results(results)
            
            if not flat_data:
                return "No data to export"
            
            # Write CSV
            writer = csv.DictWriter(output, fieldnames=flat_data[0].keys())
            writer.writeheader()
            writer.writerows(flat_data)
            
            return output.getvalue()
        except Exception as e:
            logger.error(f"CSV export error: {e}")
            return "Error generating CSV"
    
    @staticmethod
    def to_markdown(results: Dict[str, Any]) -> str:
        """Export to Markdown format"""
        try:
            md = []
            md.append(f"# Scan Report")
            md.append(f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            md.append("")
            
            # URL
            if 'url' in results:
                md.append(f"## URL: {results['url']}")
                md.append("")
            
            # Status
            if 'status' in results:
                md.append(f"**Status:** {results['status']}")
                md.append("")
            
            # Scanners
            if 'scanners' in results:
                md.append("## Scan Results")
                md.append("")
                
                for scanner_name, scanner_data in results['scanners'].items():
                    md.append(f"### {scanner_name}")
                    
                    if isinstance(scanner_data, dict):
                        for key, value in scanner_data.items():
                            if isinstance(value, (list, dict)):
                                md.append(f"- **{key}:** {len(value)} items")
                            else:
                                md.append(f"- **{key}:** {value}")
                    
                    md.append("")
            
            # Summary
            if 'summary' in results:
                md.append("## Summary")
                for key, value in results['summary'].items():
                    md.append(f"- **{key}:** {value}")
                md.append("")
            
            return "\n".join(md)
        except Exception as e:
            logger.error(f"Markdown export error: {e}")
            return "Error generating Markdown"
    
    @staticmethod
    def to_html(results: Dict[str, Any]) -> str:
        """Export to HTML format"""
        try:
            html = []
            html.append("<!DOCTYPE html>")
            html.append("<html><head>")
            html.append("<meta charset='UTF-8'>")
            html.append("<title>Scan Report</title>")
            html.append("<style>")
            html.append("body { font-family: Arial, sans-serif; margin: 20px; background: #f5f5f5; }")
            html.append(".container { max-width: 1200px; margin: 0 auto; background: white; padding: 20px; border-radius: 8px; }")
            html.append("h1 { color: #333; border-bottom: 2px solid #007bff; padding-bottom: 10px; }")
            html.append("h2 { color: #555; margin-top: 20px; }")
            html.append(".info { background: #e3f2fd; padding: 10px; border-radius: 4px; margin: 10px 0; }")
            html.append(".scanner { border-left: 4px solid #007bff; padding-left: 15px; margin: 15px 0; }")
            html.append("table { width: 100%; border-collapse: collapse; margin: 10px 0; }")
            html.append("th, td { padding: 8px; text-align: left; border-bottom: 1px solid #ddd; }")
            html.append("th { background-color: #007bff; color: white; }")
            html.append("</style>")
            html.append("</head><body>")
            html.append("<div class='container'>")
            html.append(f"<h1>🔍 Scan Report</h1>")
            html.append(f"<div class='info'>Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</div>")
            
            if 'url' in results:
                html.append(f"<h2>URL: <a href='{results['url']}'>{results['url']}</a></h2>")
            
            if 'scanners' in results:
                html.append("<h2>Scan Results</h2>")
                
                for scanner_name, scanner_data in results['scanners'].items():
                    html.append(f"<div class='scanner'>")
                    html.append(f"<h3>{scanner_name}</h3>")
                    
                    if isinstance(scanner_data, dict):
                        html.append("<table>")
                        html.append("<tr><th>Property</th><th>Value</th></tr>")
                        for key, value in scanner_data.items():
                            if not isinstance(value, (list, dict)):
                                html.append(f"<tr><td>{key}</td><td>{value}</td></tr>")
                        html.append("</table>")
                    
                    html.append("</div>")
            
            html.append("</div></body></html>")
            
            return "\n".join(html)
        except Exception as e:
            logger.error(f"HTML export error: {e}")
            return "<html><body>Error generating HTML</body></html>"
    
    @staticmethod
    def to_text_report(results: Dict[str, Any]) -> str:
        """Export to plain text report"""
        try:
            lines = []
            lines.append("=" * 60)
            lines.append("SCAN REPORT")
            lines.append("=" * 60)
            lines.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            lines.append("")
            
            if 'url' in results:
                lines.append(f"URL: {results['url']}")
                lines.append("")
            
            if 'status' in results:
                lines.append(f"Status: {results['status']}")
                lines.append("")
            
            if 'scanners' in results:
                lines.append("-" * 60)
                lines.append("SCAN RESULTS")
                lines.append("-" * 60)
                lines.append("")
                
                for scanner_name, scanner_data in results['scanners'].items():
                    lines.append(f"[{scanner_name}]")
                    
                    if isinstance(scanner_data, dict):
                        for key, value in scanner_data.items():
                            if isinstance(value, list):
                                lines.append(f"  {key}: {len(value)} items")
                            elif isinstance(value, dict):
                                lines.append(f"  {key}: {len(value)} properties")
                            else:
                                lines.append(f"  {key}: {value}")
                    
                    lines.append("")
            
            lines.append("=" * 60)
            
            return "\n".join(lines)
        except Exception as e:
            logger.error(f"Text report error: {e}")
            return "Error generating text report"
    
    @staticmethod
    def _flatten_results(results: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Flatten nested results for CSV export"""
        flat_data = []
        
        if 'scanners' in results:
            for scanner_name, scanner_data in results['scanners'].items():
                if isinstance(scanner_data, dict):
                    row = {
                        'scanner': scanner_name,
                        'url': results.get('url', 'N/A')
                    }
                    
                    # Add simple values only
                    for key, value in scanner_data.items():
                        if not isinstance(value, (list, dict)):
                            row[key] = value
                    
                    flat_data.append(row)
        
        return flat_data
    
    @staticmethod
    def create_shareable_link(results: Dict[str, Any], format: str = 'json') -> str:
        """Create shareable content"""
        # This would integrate with a paste service or file sharing
        # For now, return the formatted content
        
        if format == 'json':
            return ExportHandler.to_json(results)
        elif format == 'csv':
            return ExportHandler.to_csv(results)
        elif format == 'markdown':
            return ExportHandler.to_markdown(results)
        elif format == 'html':
            return ExportHandler.to_html(results)
        else:
            return ExportHandler.to_text_report(results)
