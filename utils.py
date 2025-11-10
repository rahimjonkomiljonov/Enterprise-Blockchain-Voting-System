"""
Utility functions for PDF export, analytics, and notifications
"""
import datetime
from typing import Dict, List
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
import io

def generate_election_report_pdf(election_data: Dict, results: Dict, 
                                 blockchain_data: Dict) -> bytes:
    """
    Generate a comprehensive PDF report for an election
    
    Args:
        election_data: Dictionary with election details
        results: Dictionary with {candidate_id: vote_count}
        blockchain_data: Dictionary with blockchain verification info
    
    Returns:
        bytes: PDF file content
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter,
                           rightMargin=72, leftMargin=72,
                           topMargin=72, bottomMargin=18)
    
    # Container for the 'Flowable' objects
    elements = []
    
    # Get styles
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=24,
        textColor=colors.HexColor('#1f77b4'),
        spaceAfter=30,
        alignment=TA_CENTER
    )
    
    heading_style = ParagraphStyle(
        'CustomHeading',
        parent=styles['Heading2'],
        fontSize=16,
        textColor=colors.HexColor('#2c3e50'),
        spaceAfter=12,
        spaceBefore=12
    )
    
    # Title
    title = Paragraph(f"<b>Election Report</b><br/>{election_data['title']}", title_style)
    elements.append(title)
    elements.append(Spacer(1, 12))
    
    # Election Information Section
    elements.append(Paragraph("<b>Election Information</b>", heading_style))
    
    info_data = [
        ['Election Title:', election_data['title']],
        ['Description:', election_data.get('description', 'N/A')],
        ['Start Time:', election_data['start_time']],
        ['End Time:', election_data['end_time']],
        ['Status:', election_data['status'].upper()],
        ['Report Generated:', datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')]
    ]
    
    info_table = Table(info_data, colWidths=[2*inch, 4*inch])
    info_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#ecf0f1')),
        ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ('TOPPADDING', (0, 0), (-1, -1), 8),
        ('GRID', (0, 0), (-1, -1), 1, colors.grey)
    ]))
    
    elements.append(info_table)
    elements.append(Spacer(1, 20))
    
    # Blockchain Verification Section
    elements.append(Paragraph("<b>Blockchain Verification</b>", heading_style))
    
    verification_color = colors.green if blockchain_data['is_valid'] else colors.red
    verification_status = "✓ VALID" if blockchain_data['is_valid'] else "✗ INVALID"
    
    blockchain_info = [
        ['Blockchain Status:', verification_status],
        ['Total Blocks:', str(blockchain_data['total_blocks'])],
        ['Total Votes Counted:', str(blockchain_data['total_votes'])],
        ['Chain Hash (Latest):', blockchain_data['latest_hash'][:32] + '...'],
        ['Difficulty Level:', str(blockchain_data['difficulty'])],
        ['Verification Message:', blockchain_data['message']]
    ]
    
    blockchain_table = Table(blockchain_info, colWidths=[2*inch, 4*inch])
    blockchain_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#ecf0f1')),
        ('BACKGROUND', (1, 0), (1, 0), verification_color),
        ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
        ('TEXTCOLOR', (1, 0), (1, 0), colors.white),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('FONTNAME', (1, 0), (1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ('TOPPADDING', (0, 0), (-1, -1), 8),
        ('GRID', (0, 0), (-1, -1), 1, colors.grey)
    ]))
    
    elements.append(blockchain_table)
    elements.append(Spacer(1, 20))
    
    # Results Section
    elements.append(Paragraph("<b>Election Results</b>", heading_style))
    
    # Sort results by vote count (descending)
    sorted_results = sorted(results.items(), key=lambda x: x[1], reverse=True)
    
    # Calculate total votes
    total_votes = sum(results.values())
    
    # Create results table
    results_data = [['Rank', 'Candidate', 'Votes', 'Percentage']]
    
    for rank, (candidate_name, vote_count) in enumerate(sorted_results, 1):
        percentage = (vote_count / total_votes * 100) if total_votes > 0 else 0
        results_data.append([
            str(rank),
            candidate_name,
            str(vote_count),
            f"{percentage:.2f}%"
        ])
    
    # Add total row
    results_data.append(['', 'TOTAL', str(total_votes), '100.00%'])
    
    results_table = Table(results_data, colWidths=[0.75*inch, 3*inch, 1*inch, 1.25*inch])
    results_table.setStyle(TableStyle([
        # Header row
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#3498db')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 11),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        
        # Data rows
        ('BACKGROUND', (0, 1), (-1, -2), colors.beige),
        ('TEXTCOLOR', (0, 1), (-1, -1), colors.black),
        ('ALIGN', (0, 1), (0, -1), 'CENTER'),
        ('ALIGN', (2, 1), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 1), (-1, -1), 10),
        ('TOPPADDING', (0, 1), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 1), (-1, -1), 8),
        
        # Total row
        ('BACKGROUND', (0, -1), (-1, -1), colors.HexColor('#95a5a6')),
        ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
        ('TEXTCOLOR', (0, -1), (-1, -1), colors.white),
        
        # Grid
        ('GRID', (0, 0), (-1, -1), 1, colors.grey)
    ]))
    
    elements.append(results_table)
    elements.append(Spacer(1, 20))
    
    # Winner Announcement (if applicable)
    if sorted_results and total_votes > 0:
        winner_name, winner_votes = sorted_results[0]
        winner_percentage = (winner_votes / total_votes * 100)
        
        winner_style = ParagraphStyle(
            'Winner',
            parent=styles['Normal'],
            fontSize=14,
            textColor=colors.HexColor('#27ae60'),
            spaceAfter=12,
            alignment=TA_CENTER,
            fontName='Helvetica-Bold'
        )
        
        winner_text = f"🏆 Winner: {winner_name} with {winner_votes} votes ({winner_percentage:.2f}%)"
        elements.append(Paragraph(winner_text, winner_style))
    
    elements.append(Spacer(1, 30))
    
    # Footer with disclaimer
    disclaimer_style = ParagraphStyle(
        'Disclaimer',
        parent=styles['Normal'],
        fontSize=8,
        textColor=colors.grey,
        alignment=TA_CENTER
    )
    
    disclaimer_text = """
    <b>BLOCKCHAIN VERIFICATION GUARANTEE</b><br/>
    This report is generated from a cryptographically secure blockchain. 
    All votes are permanently recorded and cannot be altered without detection.
    The blockchain hash serves as a tamper-proof seal of election integrity.<br/>
    <br/>
    <i>Enterprise Voting System - Blockchain-Verified Elections</i>
    """
    
    elements.append(Paragraph(disclaimer_text, disclaimer_style))
    
    # Build PDF
    doc.build(elements)
    
    # Get PDF content
    pdf_content = buffer.getvalue()
    buffer.close()
    
    return pdf_content


def generate_voter_receipt_pdf(receipt_data: Dict, election_title: str, 
                               candidate_name: str) -> bytes:
    """
    Generate a personal voting receipt PDF for a voter
    
    Args:
        receipt_data: Dictionary with voter receipt information
        election_title: Title of the election
        candidate_name: Name of the candidate voted for
    
    Returns:
        bytes: PDF file content
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter,
                           rightMargin=72, leftMargin=72,
                           topMargin=72, bottomMargin=18)
    
    elements = []
    styles = getSampleStyleSheet()
    
    # Title
    title_style = ParagraphStyle(
        'Title',
        parent=styles['Heading1'],
        fontSize=20,
        textColor=colors.HexColor('#2c3e50'),
        spaceAfter=30,
        alignment=TA_CENTER
    )
    
    title = Paragraph("🗳️ <b>Voting Receipt</b>", title_style)
    elements.append(title)
    elements.append(Spacer(1, 20))
    
    # Election info
    info_style = ParagraphStyle(
        'Info',
        parent=styles['Normal'],
        fontSize=12,
        spaceAfter=6,
        alignment=TA_CENTER
    )
    
    elements.append(Paragraph(f"<b>Election:</b> {election_title}", info_style))
    elements.append(Paragraph(f"<b>Your Vote:</b> {candidate_name}", info_style))
    elements.append(Spacer(1, 20))
    
    # Receipt details
    receipt_info = [
        ['Voter ID:', receipt_data['voter_id']],
        ['Block Number:', str(receipt_data['block_number'])],
        ['Block Hash:', receipt_data['block_hash'][:40] + '...'],
        ['Timestamp:', receipt_data['timestamp']],
        ['Status:', receipt_data['verification']]
    ]
    
    receipt_table = Table(receipt_info, colWidths=[2*inch, 4*inch])
    receipt_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#ecf0f1')),
        ('BACKGROUND', (1, -1), (1, -1), colors.HexColor('#27ae60')),
        ('TEXTCOLOR', (0, 0), (-1, -2), colors.black),
        ('TEXTCOLOR', (1, -1), (1, -1), colors.white),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('FONTNAME', (1, -1), (1, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 10),
        ('TOPPADDING', (0, 0), (-1, -1), 10),
        ('GRID', (0, 0), (-1, -1), 1, colors.grey)
    ]))
    
    elements.append(receipt_table)
    elements.append(Spacer(1, 30))
    
    # Verification message
    verify_style = ParagraphStyle(
        'Verify',
        parent=styles['Normal'],
        fontSize=10,
        textColor=colors.HexColor('#27ae60'),
        alignment=TA_CENTER,
        fontName='Helvetica-Bold'
    )
    
    elements.append(Paragraph("✓ Your vote has been securely recorded on the blockchain", verify_style))
    elements.append(Spacer(1, 10))
    
    # Footer
    footer_style = ParagraphStyle(
        'Footer',
        parent=styles['Normal'],
        fontSize=8,
        textColor=colors.grey,
        alignment=TA_CENTER
    )
    
    footer_text = """
    <b>How to verify your vote:</b><br/>
    Your vote is permanently recorded in the blockchain and cannot be altered.
    The block hash above serves as cryptographic proof that your vote was counted.
    You can verify this hash in the blockchain explorer at any time.<br/>
    <br/>
    <i>Keep this receipt for your records</i>
    """
    
    elements.append(Paragraph(footer_text, footer_style))
    
    # Build PDF
    doc.build(elements)
    
    pdf_content = buffer.getvalue()
    buffer.close()
    
    return pdf_content


def calculate_analytics(blockchain, candidates_dict: Dict) -> Dict:
    """
    Calculate detailed analytics for an election
    
    Args:
        blockchain: Blockchain object
        candidates_dict: Dictionary of {candidate_id: candidate_name}
    
    Returns:
        Dictionary with analytics data
    """
    analytics = {
        'total_votes': 0,
        'total_blocks': len(blockchain.chain),
        'pending_votes': len(blockchain.pending_votes),
        'registered_voters': len(blockchain.registered_voters),
        'results': {},
        'vote_timeline': [],
        'block_statistics': []
    }
    
    # Get results
    results = blockchain.get_results(candidates_dict)
    
    # Check if results contain errors
    is_error = any(isinstance(val, str) and "Error" in val for val in results.values())
    
    if not is_error:
        analytics['results'] = results
        analytics['total_votes'] = sum(results.values())
    
    # Calculate vote timeline (votes per block)
    for block in blockchain.chain:
        if block.block_number > 0:  # Skip genesis block
            analytics['vote_timeline'].append({
                'block_number': block.block_number,
                'timestamp': str(block.timestamp),
                'vote_count': len(block.list_of_votes)
            })
            
            # Block statistics
            analytics['block_statistics'].append({
                'block_number': block.block_number,
                'votes': len(block.list_of_votes),
                'proof': block.proof,
                'hash': block.block_hash[:16] + '...'
            })
    
    return analytics


def format_election_summary(election, blockchain, candidates_dict: Dict) -> str:
    """
    Generate a text summary of an election
    
    Args:
        election: Election database object
        blockchain: Blockchain object
        candidates_dict: Dictionary of candidates
    
    Returns:
        Formatted text summary
    """
    analytics = calculate_analytics(blockchain, candidates_dict)
    is_valid, message = blockchain.is_chain_valid()
    
    summary = f"""
ELECTION SUMMARY
================

Title: {election.title}
Status: {election.status.upper()}
Period: {election.start_time} to {election.end_time}

STATISTICS
----------
Total Votes Cast: {analytics['total_votes']}
Pending Votes: {analytics['pending_votes']}
Registered Voters: {analytics['registered_voters']}
Blocks Mined: {analytics['total_blocks']}

BLOCKCHAIN STATUS
-----------------
Valid: {'✓ YES' if is_valid else '✗ NO'}
Message: {message}
Difficulty: {blockchain.difficulty}

RESULTS
-------
"""
    
    if analytics['results']:
        sorted_results = sorted(analytics['results'].items(), 
                              key=lambda x: x[1], reverse=True)
        for rank, (cand_id, votes) in enumerate(sorted_results, 1):
            cand_name = candidates_dict.get(cand_id, cand_id)
            percentage = (votes / analytics['total_votes'] * 100) if analytics['total_votes'] > 0 else 0
            summary += f"{rank}. {cand_name}: {votes} votes ({percentage:.1f}%)\n"
    else:
        summary += "No votes counted yet.\n"
    
    return summary
