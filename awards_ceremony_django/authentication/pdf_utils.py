from io import BytesIO
from reportlab.lib.pagesizes import letter, A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch, cm
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT, TA_JUSTIFY
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from django.conf import settings
from django.utils import timezone
import uuid
import os

def generate_invoice_pdf(invoice_data):
    """
    Generate a professional PDF invoice with improved formatting and design.
    
    Args:
        invoice_data (dict): Invoice information including:
            - invoice_number
            - customer_name
            - customer_email
            - customer_address
            - amount
            - description
            - items (list of dicts with name, quantity, price)
            - tax_rate
            - due_date
            - purpose (payment purpose)
    
    Returns:
        bytes: PDF content as bytes
    """
    # Create a file-like buffer to receive PDF data
    buffer = BytesIO()
    
    # Create the PDF object, using the BytesIO object as its "file."
    doc = SimpleDocTemplate(buffer, pagesize=A4, 
                           leftMargin=1*cm, rightMargin=1*cm, 
                           topMargin=1*cm, bottomMargin=1*cm)
    
    # Container for the 'Flowable' objects
    elements = []
    
    # Get styles
    styles = getSampleStyleSheet()
    
    # Create professional custom styles
    title_style = ParagraphStyle(
        'InvoiceTitle',
        parent=styles['Heading1'],
        fontSize=24,
        spaceAfter=20,
        alignment=TA_CENTER,
        textColor=colors.darkblue,
        fontName='Helvetica-Bold'
    )
    
    subtitle_style = ParagraphStyle(
        'InvoiceSubtitle',
        parent=styles['Normal'],
        fontSize=12,
        spaceAfter=15,
        alignment=TA_CENTER,
        textColor=colors.grey,
        fontName='Helvetica'
    )
    
    section_header_style = ParagraphStyle(
        'SectionHeader',
        parent=styles['Heading2'],
        fontSize=14,
        spaceAfter=8,
        spaceBefore=15,
        textColor=colors.darkblue,
        fontName='Helvetica-Bold'
    )
    
    normal_style = ParagraphStyle(
        'NormalText',
        parent=styles['Normal'],
        fontSize=10,
        spaceAfter=6,
        fontName='Helvetica'
    )
    
    bold_style = ParagraphStyle(
        'BoldText',
        parent=styles['Normal'],
        fontSize=10,
        spaceAfter=6,
        fontName='Helvetica-Bold'
    )
    
    # Add professional header
    elements.append(Paragraph("INVOICE", title_style))
    elements.append(Paragraph("Awards Ceremony Platform", subtitle_style))
    elements.append(Spacer(1, 20))
    
    # Create two-column layout for invoice details and customer info
    invoice_number = invoice_data.get('invoice_number', f'INV-{uuid.uuid4().hex[:8].upper()}')
    invoice_date = timezone.now().strftime('%B %d, %Y')
    due_date = invoice_data.get('due_date', '')
    
    # Invoice details (left column)
    invoice_details = [
        ['<b>Invoice Number:</b>', invoice_number],
        ['<b>Invoice Date:</b>', invoice_date],
        ['<b>Due Date:</b>', due_date if due_date else 'Upon Receipt'],
    ]
    
    invoice_table = Table(invoice_details, colWidths=[2*inch, 3*inch])
    invoice_table.setStyle(TableStyle([
        ('ALIGN', (0, 0), (0, -1), 'LEFT'),
        ('ALIGN', (1, 0), (1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
    ]))
    
    # Customer information (right column)
    customer_name = invoice_data.get('customer_name', '')
    customer_email = invoice_data.get('customer_email', '')
    customer_address = invoice_data.get('customer_address', '')
    
    customer_details = [
        ['<b>Bill To:</b>', ''],
        ['', customer_name],
        ['', customer_email],
        ['', customer_address],
    ]
    
    customer_table = Table(customer_details, colWidths=[1*inch, 4*inch])
    customer_table.setStyle(TableStyle([
        ('ALIGN', (0, 0), (0, -1), 'LEFT'),
        ('ALIGN', (1, 0), (1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
    ]))
    
    # Combine invoice and customer tables side by side
    combined_table = Table([[invoice_table, customer_table]], colWidths=[5*inch, 5*inch])
    combined_table.setStyle(TableStyle([
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
    ]))
    
    elements.append(combined_table)
    elements.append(Spacer(1, 25))
    
    # Add payment purpose section
    purpose = invoice_data.get('purpose', invoice_data.get('description', 'Service Payment'))
    elements.append(Paragraph("Payment Purpose:", section_header_style))
    elements.append(Paragraph(purpose, normal_style))
    elements.append(Spacer(1, 15))
    
    # Add items table with professional styling
    elements.append(Paragraph("Invoice Items:", section_header_style))
    
    # Prepare items data
    items_data = [['<b>Description</b>', '<b>Quantity</b>', '<b>Unit Price</b>', '<b>Total</b>']]
    
    items = invoice_data.get('items', [])
    if not items:
        # If no items provided, create a single item from description and amount
        description = invoice_data.get('description', 'Service')
        amount = invoice_data.get('amount', 0)
        items_data.append([description, '1', f'₹{amount:.2f}', f'₹{amount:.2f}'])
    else:
        for item in items:
            quantity = item.get('quantity', 1)
            unit_price = item.get('price', 0)
            total = quantity * unit_price
            items_data.append([
                item.get('name', ''),
                str(quantity),
                f'₹{unit_price:.2f}',
                f'₹{total:.2f}'
            ])
    
    items_table = Table(items_data, colWidths=[4*inch, 1.5*inch, 1.5*inch, 1.5*inch])
    items_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.darkblue),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('ALIGN', (0, 1), (0, -1), 'LEFT'),  # Description column left-aligned
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.lightgrey]),
    ]))
    elements.append(items_table)
    elements.append(Spacer(1, 20))
    
    # Calculate totals
    subtotal = sum(
        item.get('quantity', 1) * item.get('price', 0) 
        for item in items
    ) if items else invoice_data.get('amount', 0)
    
    tax_rate = invoice_data.get('tax_rate', 0)
    tax_amount = subtotal * (tax_rate / 100)
    total = subtotal + tax_amount
    
    # Add totals with professional styling
    totals_data = [
        ['<b>Subtotal:</b>', f'₹{subtotal:.2f}'],
        ['<b>Tax ({:.1f}%):</b>'.format(tax_rate), f'₹{tax_amount:.2f}'],
        ['<b>Total Amount:</b>', f'<b>₹{total:.2f}</b>'],
    ]
    
    totals_table = Table(totals_data, colWidths=[5*inch, 2*inch])
    totals_table.setStyle(TableStyle([
        ('ALIGN', (0, 0), (0, -1), 'RIGHT'),
        ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 0), (-1, -1), 12),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('LINEABOVE', (0, -1), (-1, -1), 1, colors.darkblue),
        ('LINEABOVE', (0, -2), (-1, -2), 0.5, colors.grey),
    ]))
    elements.append(totals_table)
    elements.append(Spacer(1, 30))
    
    # Add professional footer
    footer_text = f"""
    <b>Payment Terms:</b><br/>
    • Payment is due upon receipt of this invoice<br/>
    • Please include invoice number with your payment<br/>
    • For questions about this invoice, please contact us<br/><br/>
    
    <b>Contact Information:</b><br/>
    Email: {getattr(settings, 'DEFAULT_FROM_EMAIL', 'support@awards.com')}<br/>
    Phone: +91-XXXXXXXXXX<br/>
    Address: Awards Ceremony Platform, India<br/><br/>
    
    <i>Thank you for your business!</i>
    """
    
    footer_style = ParagraphStyle(
        'Footer',
        parent=styles['Normal'],
        fontSize=9,
        spaceAfter=0,
        fontName='Helvetica',
        textColor=colors.grey,
        alignment=TA_CENTER
    )
    
    elements.append(Paragraph(footer_text, footer_style))
    
    # Build the PDF
    doc.build(elements)
    
    # Get the value of the BytesIO buffer and return it
    return buffer.getvalue()

def generate_payment_receipt_pdf(payment_data):
    """
    Generate a professional PDF payment receipt with improved formatting and design.
    
    Args:
        payment_data (dict): Payment information including:
            - transaction_id
            - customer_name
            - customer_email
            - amount
            - payment_method
            - description
            - payment_date
            - status
    
    Returns:
        bytes: PDF content as bytes
    """
    # Create a file-like buffer to receive PDF data
    buffer = BytesIO()
    
    # Create the PDF object, using the BytesIO object as its "file."
    doc = SimpleDocTemplate(buffer, pagesize=A4, 
                           leftMargin=1*cm, rightMargin=1*cm, 
                           topMargin=1*cm, bottomMargin=1*cm)
    
    # Container for the 'Flowable' objects
    elements = []
    
    # Get styles
    styles = getSampleStyleSheet()
    
    # Create professional custom styles
    title_style = ParagraphStyle(
        'ReceiptTitle',
        parent=styles['Heading1'],
        fontSize=24,
        spaceAfter=20,
        alignment=TA_CENTER,
        textColor=colors.darkgreen,
        fontName='Helvetica-Bold'
    )
    
    subtitle_style = ParagraphStyle(
        'ReceiptSubtitle',
        parent=styles['Normal'],
        fontSize=12,
        spaceAfter=15,
        alignment=TA_CENTER,
        textColor=colors.grey,
        fontName='Helvetica'
    )
    
    section_header_style = ParagraphStyle(
        'SectionHeader',
        parent=styles['Heading2'],
        fontSize=14,
        spaceAfter=8,
        spaceBefore=15,
        textColor=colors.darkgreen,
        fontName='Helvetica-Bold'
    )
    
    normal_style = ParagraphStyle(
        'NormalText',
        parent=styles['Normal'],
        fontSize=10,
        spaceAfter=6,
        fontName='Helvetica'
    )
    
    # Add professional header with CSC India logo
    try:
        logo_path = os.path.join(settings.STATIC_ROOT, 'images', 'csclogo.png')
        if not os.path.exists(logo_path):
            logo_path = os.path.join(settings.BASE_DIR, 'static', 'images', 'csclogo.png')
        
        if os.path.exists(logo_path):
            logo = Image(logo_path, width=2*inch, height=1*inch)
            logo.hAlign = 'CENTER'
            elements.append(logo)
            elements.append(Spacer(1, 15))
    except Exception as e:
        # If logo loading fails, continue without it
        pass
    
    elements.append(Paragraph("PAYMENT RECEIPT", title_style))
    elements.append(Paragraph("Awards Ceremony Platform", subtitle_style))
    elements.append(Paragraph("CSC India", subtitle_style))
    elements.append(Spacer(1, 20))
    
    # Create two-column layout for receipt details and customer info
    transaction_id = payment_data.get('transaction_id', '')
    payment_date = payment_data.get('payment_date', timezone.now().strftime('%B %d, %Y at %I:%M %p'))
    payment_method = payment_data.get('payment_method', '')
    status = payment_data.get('status', 'Completed')
    
    # Receipt details (left column)
    receipt_details = [
        ['<b>Receipt Number:</b>', f"RCP-{payment_data.get('receipt_number', '000000')}"],
        ['<b>Transaction ID:</b>', transaction_id],
        ['<b>Payment Date:</b>', payment_date],
        ['<b>Payment Method:</b>', payment_method],
        ['<b>Status:</b>', status],
    ]
    
    receipt_table = Table(receipt_details, colWidths=[2*inch, 3*inch])
    receipt_table.setStyle(TableStyle([
        ('ALIGN', (0, 0), (0, -1), 'LEFT'),
        ('ALIGN', (1, 0), (1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
    ]))
    
    # Customer information (right column)
    customer_name = payment_data.get('customer_name', '')
    customer_email = payment_data.get('customer_email', '')
    
    customer_details = [
        ['<b>Customer Details:</b>', ''],
        ['', customer_name],
        ['', customer_email],
    ]
    
    customer_table = Table(customer_details, colWidths=[1*inch, 4*inch])
    customer_table.setStyle(TableStyle([
        ('ALIGN', (0, 0), (0, -1), 'LEFT'),
        ('ALIGN', (1, 0), (1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
    ]))
    
    # Combine receipt and customer tables side by side
    combined_table = Table([[receipt_table, customer_table]], colWidths=[5*inch, 5*inch])
    combined_table.setStyle(TableStyle([
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
    ]))
    
    elements.append(combined_table)
    elements.append(Spacer(1, 25))
    
    # Add payment purpose section
    purpose = payment_data.get('description', 'Service Payment')
    elements.append(Paragraph("Payment Purpose:", section_header_style))
    elements.append(Paragraph(purpose, normal_style))
    elements.append(Spacer(1, 15))
    
    # Add payment details with professional styling
    elements.append(Paragraph("Payment Summary:", section_header_style))
    
    amount = payment_data.get('amount', 0)
    currency = payment_data.get('currency', '₹')
    
    payment_summary = [
        ['<b>Description</b>', '<b>Amount</b>'],
        [purpose, f'{currency}{amount:.2f}'],
    ]
    
    payment_table = Table(payment_summary, colWidths=[5*inch, 2*inch])
    payment_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.darkgreen),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('ALIGN', (0, 1), (0, 1), 'LEFT'),  # Description left-aligned
        ('ALIGN', (1, 1), (1, 1), 'RIGHT'),  # Amount right-aligned
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('LINEBELOW', (0, 1), (-1, 1), 1, colors.darkgreen),
    ]))
    elements.append(payment_table)
    elements.append(Spacer(1, 20))
    
    # Add total amount with emphasis
    total_data = [
        ['<b>Total Amount Paid:</b>', f'<b>{currency}{amount:.2f}</b>'],
    ]
    
    total_table = Table(total_data, colWidths=[5*inch, 2*inch])
    total_table.setStyle(TableStyle([
        ('ALIGN', (0, 0), (0, -1), 'RIGHT'),
        ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 14),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('LINEABOVE', (0, 0), (-1, 0), 2, colors.darkgreen),
        ('BACKGROUND', (0, 0), (-1, 0), colors.lightgreen),
    ]))
    elements.append(total_table)
    elements.append(Spacer(1, 30))
    
    # Add signature block for print validity
    signature_data = [
        ['', ''],
        ['', ''],
        ['', ''],
        ['<b>Authorized Signature</b>', '<b>Date</b>'],
        ['', ''],
        ['', ''],
        ['<i>This receipt is valid for printing and official records</i>', ''],
    ]
    
    signature_table = Table(signature_data, colWidths=[4*inch, 3*inch])
    signature_table.setStyle(TableStyle([
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('LINEABOVE', (0, 3), (-1, 3), 1, colors.darkgreen),
        ('LINEBELOW', (0, 3), (-1, 3), 1, colors.darkgreen),
    ]))
    
    elements.append(signature_table)
    elements.append(Spacer(1, 20))
    
    # Add professional footer
    footer_text = f"""
    <b>Payment Confirmation:</b><br/>
    • This receipt serves as proof of payment for your records<br/>
    • Payment has been successfully processed and confirmed<br/>
    • Please retain this receipt for your financial records<br/><br/>
    
    <b>Contact Information:</b><br/>
    Email: {getattr(settings, 'DEFAULT_FROM_EMAIL', 'support@awards.com')}<br/>
    Phone: +91-XXXXXXXXXX<br/>
    Address: Awards Ceremony Platform, India<br/><br/>
    
    <i>Thank you for your payment!</i>
    """
    
    footer_style = ParagraphStyle(
        'Footer',
        parent=styles['Normal'],
        fontSize=9,
        spaceAfter=0,
        fontName='Helvetica',
        textColor=colors.grey,
        alignment=TA_CENTER
    )
    
    elements.append(Paragraph(footer_text, footer_style))
    
    # Build the PDF
    doc.build(elements)
    
    # Get the value of the BytesIO buffer and return it
    return buffer.getvalue()

def generate_nomination_receipt_pdf(nomination):
    """
    Generate a professional PDF receipt for nomination submission with improved formatting and design.
    
    Args:
        nomination: Nomination object
    
    Returns:
        bytes: PDF content as bytes
    """
    # Create a file-like buffer to receive PDF data
    buffer = BytesIO()
    
    # Create the PDF object, using the BytesIO object as its "file."
    doc = SimpleDocTemplate(buffer, pagesize=A4, 
                           leftMargin=1.5*cm, rightMargin=1.5*cm, 
                           topMargin=1.5*cm, bottomMargin=1.5*cm)
    
    # Container for the 'Flowable' objects
    elements = []
    
    # Get styles
    styles = getSampleStyleSheet()
    
    # Create professional custom styles with Roboto-like font
    title_style = ParagraphStyle(
        'NominationTitle',
        parent=styles['Heading1'],
        fontSize=28,
        spaceAfter=25,
        alignment=TA_CENTER,
        textColor=colors.darkblue,
        fontName='Helvetica-Bold'
    )
    
    subtitle_style = ParagraphStyle(
        'NominationSubtitle',
        parent=styles['Normal'],
        fontSize=14,
        spaceAfter=20,
        alignment=TA_CENTER,
        textColor=colors.grey,
        fontName='Helvetica'
    )
    
    section_header_style = ParagraphStyle(
        'SectionHeader',
        parent=styles['Heading2'],
        fontSize=16,
        spaceAfter=10,
        spaceBefore=20,
        textColor=colors.darkblue,
        fontName='Helvetica-Bold'
    )
    
    normal_style = ParagraphStyle(
        'NormalText',
        parent=styles['Normal'],
        fontSize=11,
        spaceAfter=8,
        fontName='Helvetica'
    )
    
    label_style = ParagraphStyle(
        'LabelText',
        parent=styles['Normal'],
        fontSize=11,
        spaceAfter=4,
        fontName='Helvetica-Bold',
        textColor=colors.darkblue
    )
    
    value_style = ParagraphStyle(
        'ValueText',
        parent=styles['Normal'],
        fontSize=11,
        spaceAfter=8,
        fontName='Helvetica'
    )
    
    # Add professional header with CSC India logo
    try:
        logo_path = os.path.join(settings.STATIC_ROOT, 'images', 'csclogo.png')
        if not os.path.exists(logo_path):
            logo_path = os.path.join(settings.BASE_DIR, 'static', 'images', 'csclogo.png')
        
        if os.path.exists(logo_path):
            logo = Image(logo_path, width=2*inch, height=1*inch)
            logo.hAlign = 'CENTER'
            elements.append(logo)
            elements.append(Spacer(1, 15))
    except Exception as e:
        # If logo loading fails, continue without it
        pass
    
    elements.append(Paragraph("NATIONAL TEACHERS DAY AWARDS 2025", title_style))
    elements.append(Paragraph("Celebrating Excellence in Education", subtitle_style))
    elements.append(Paragraph("CSC India", subtitle_style))
    elements.append(Spacer(1, 30))
    
    # Add receipt number prominently
    receipt_number = f'NOM-{nomination.id:06d}'
    elements.append(Paragraph(f"<b>Nomination Reference ID:</b> {receipt_number}", label_style))
    elements.append(Spacer(1, 20))
    
    # Create main content sections
    elements.append(Paragraph("NOMINATION DETAILS", section_header_style))
    
    # Nominee Information
    nominee_name = f"{getattr(nomination, 'nominee_prefix', '')} {getattr(nomination, 'nominee_full_name', nomination.nominee.get_full_name())}".strip()
    nominee_email = getattr(nomination, 'nominee_email', nomination.nominee.email)
    nominee_phone = getattr(nomination, 'nominee_mobile', 'N/A')
    
    nominee_data = [
        ['<b>Nominee Name:</b>', nominee_name],
        ['<b>Email:</b>', nominee_email],
        ['<b>Phone:</b>', nominee_phone],
        ['<b>Position:</b>', getattr(nomination, 'nominee_position', 'N/A')],
        ['<b>Institution:</b>', getattr(nomination, 'nominee_institution', 'N/A')],
    ]
    
    nominee_table = Table(nominee_data, colWidths=[2.5*inch, 4*inch])
    nominee_table.setStyle(TableStyle([
        ('ALIGN', (0, 0), (0, -1), 'LEFT'),
        ('ALIGN', (1, 0), (1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 0), (-1, -1), 11),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('BACKGROUND', (0, 0), (0, -1), colors.lightgrey),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
    ]))
    
    elements.append(nominee_table)
    elements.append(Spacer(1, 20))
    
    # Award Information
    elements.append(Paragraph("AWARD INFORMATION", section_header_style))
    
    award_name = getattr(nomination, 'award_name', 'N/A')
    category_name = nomination.category.name if nomination.category else 'N/A'
    industry = getattr(nomination, 'industry', 'N/A')
    
    award_data = [
        ['<b>Award Title:</b>', award_name],
        ['<b>Category:</b>', category_name],
        ['<b>Industry:</b>', industry],
        ['<b>Submission Date:</b>', nomination.submitted_at.strftime('%B %d, %Y at %I:%M %p')],
        ['<b>Status:</b>', nomination.get_status_display()],
    ]
    
    award_table = Table(award_data, colWidths=[2.5*inch, 4*inch])
    award_table.setStyle(TableStyle([
        ('ALIGN', (0, 0), (0, -1), 'LEFT'),
        ('ALIGN', (1, 0), (1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 0), (-1, -1), 11),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('BACKGROUND', (0, 0), (0, -1), colors.lightgrey),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
    ]))
    
    elements.append(award_table)
    elements.append(Spacer(1, 20))
    
    # Payment Information
    if hasattr(nomination, 'payment') and nomination.payment:
        elements.append(Paragraph("PAYMENT INFORMATION", section_header_style))
        
        payment = nomination.payment
        payment_data = [
            ['<b>Transaction ID:</b>', payment.transaction_id],
            ['<b>Amount:</b>', f"₹{payment.amount:.2f}"],
            ['<b>Payment Status:</b>', payment.get_status_display()],
            ['<b>Payment Date:</b>', payment.completed_at.strftime('%B %d, %Y at %I:%M %p') if payment.completed_at else 'Pending'],
        ]
        
        payment_table = Table(payment_data, colWidths=[2.5*inch, 4*inch])
        payment_table.setStyle(TableStyle([
            ('ALIGN', (0, 0), (0, -1), 'LEFT'),
            ('ALIGN', (1, 0), (1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 11),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
            ('TOPPADDING', (0, 0), (-1, -1), 6),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('BACKGROUND', (0, 0), (0, -1), colors.lightgrey),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ]))
        
        elements.append(payment_table)
        elements.append(Spacer(1, 20))
    
    # Supporting Documents
    if nomination.documents.exists():
        elements.append(Paragraph("SUPPORTING DOCUMENTS", section_header_style))
        
        doc_data = [['<b>Document Name</b>', '<b>File Size</b>', '<b>Upload Date</b>']]
        for document in nomination.documents.all():
            doc_data.append([
                document.original_name,
                document.get_file_size_display(),
                document.uploaded_at.strftime('%B %d, %Y')
            ])
        
        doc_table = Table(doc_data, colWidths=[3*inch, 1.5*inch, 2*inch])
        doc_table.setStyle(TableStyle([
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
            ('TOPPADDING', (0, 0), (-1, -1), 4),
            ('BACKGROUND', (0, 0), (-1, 0), colors.darkblue),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ]))
        
        elements.append(doc_table)
        elements.append(Spacer(1, 20))
    
    # Signature Section
    elements.append(Paragraph("AUTHORIZATION", section_header_style))
    
    signature_data = [
        ['<b>Authorized Signature:</b>', ''],
        ['<b>Date:</b>', ''],
        ['<b>Official Stamp:</b>', ''],
    ]
    
    signature_table = Table(signature_data, colWidths=[2.5*inch, 4*inch])
    signature_table.setStyle(TableStyle([
        ('ALIGN', (0, 0), (0, -1), 'LEFT'),
        ('ALIGN', (1, 0), (1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 0), (-1, -1), 11),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('BACKGROUND', (0, 0), (0, -1), colors.lightgrey),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
    ]))
    
    elements.append(signature_table)
    elements.append(Spacer(1, 30))
    
    # Footer
    footer_style = ParagraphStyle(
        'FooterText',
        parent=styles['Normal'],
        fontSize=9,
        alignment=TA_CENTER,
        textColor=colors.grey,
        fontName='Helvetica'
    )
    
    footer_text = f"""
    <b>For support and inquiries:</b><br/>
    Email: rammohan@cscindia.org.in | Phone: +91 96665 00222<br/>
    This document is computer generated and does not require a physical signature.
    """
    
    elements.append(Paragraph(footer_text, footer_style))
    
    # Build PDF
    doc.build(elements)
    pdf = buffer.getvalue()
    buffer.close()
    
    return pdf


def generate_support_ticket_pdf(ticket):
    """Generate PDF for support ticket."""
    from io import BytesIO
    from reportlab.lib.pagesizes import letter, A4
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.lib import colors
    
    # Create buffer for PDF
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=72, leftMargin=72, topMargin=72, bottomMargin=72)
    
    # Get styles
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=18,
        spaceAfter=30,
        alignment=1  # Center alignment
    )
    
    heading_style = ParagraphStyle(
        'CustomHeading',
        parent=styles['Heading2'],
        fontSize=14,
        spaceAfter=12,
        spaceBefore=20
    )
    
    normal_style = styles['Normal']
    
    # Build PDF content
    story = []
    
    # Title
    story.append(Paragraph("CSC India Awards - Support Ticket", title_style))
    story.append(Spacer(1, 20))
    
    # Ticket Information
    story.append(Paragraph("Ticket Information", heading_style))
    
    ticket_data = [
        ['Ticket ID:', ticket.ticket_id],
        ['Subject:', ticket.subject],
        ['Issue Type:', ticket.get_issue_type_display()],
        ['Priority:', ticket.priority.title()],
        ['Status:', ticket.get_status_display()],
        ['Created:', ticket.created_at.strftime('%B %d, %Y at %H:%M')],
        ['Last Updated:', ticket.updated_at.strftime('%B %d, %Y at %H:%M')],
    ]
    
    ticket_table = Table(ticket_data, colWidths=[2*inch, 4*inch])
    ticket_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, -1), colors.grey),
        ('TEXTCOLOR', (0, 0), (0, -1), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
        ('BACKGROUND', (1, 0), (1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black)
    ]))
    story.append(ticket_table)
    story.append(Spacer(1, 20))
    
    # User Information
    story.append(Paragraph("User Information", heading_style))
    
    user_data = [
        ['Name:', ticket.full_name],
        ['Email:', ticket.email],
    ]
    
    if ticket.phone_number:
        user_data.append(['Phone:', ticket.phone_number])
    
    user_table = Table(user_data, colWidths=[2*inch, 4*inch])
    user_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, -1), colors.grey),
        ('TEXTCOLOR', (0, 0), (0, -1), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
        ('BACKGROUND', (1, 0), (1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black)
    ]))
    story.append(user_table)
    story.append(Spacer(1, 20))
    
    # Related Information
    if ticket.payment or ticket.nomination:
        story.append(Paragraph("Related Information", heading_style))
        
        related_data = []
        if ticket.payment:
            related_data.extend([
                ['Payment Transaction ID:', ticket.payment.transaction_id],
                ['Payment Amount:', f"₹{ticket.payment.amount:.2f}"],
                ['Payment Status:', ticket.payment.get_status_display()],
            ])
        
        if ticket.nomination:
            related_data.extend([
                ['Nomination Award:', ticket.nomination.award_name or ticket.nomination.category.name],
                ['Nomination Status:', ticket.nomination.get_status_display()],
            ])
        
        if related_data:
            related_table = Table(related_data, colWidths=[2*inch, 4*inch])
            related_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (0, -1), colors.grey),
                ('TEXTCOLOR', (0, 0), (0, -1), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 0), (-1, -1), 10),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
                ('BACKGROUND', (1, 0), (1, -1), colors.beige),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))
            story.append(related_table)
            story.append(Spacer(1, 20))
    
    # Message
    story.append(Paragraph("Message", heading_style))
    story.append(Paragraph(ticket.message, normal_style))
    story.append(Spacer(1, 20))
    
    # Attachments
    if ticket.attachments.exists():
        story.append(Paragraph("Attachments", heading_style))
        
        attachment_data = [['File Name', 'Size', 'Type']]
        for attachment in ticket.attachments.all():
            attachment_data.append([
                attachment.original_filename,
                attachment.get_file_size_display(),
                attachment.file_type.upper()
            ])
        
        attachment_table = Table(attachment_data, colWidths=[3*inch, 1.5*inch, 1.5*inch])
        attachment_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        story.append(attachment_table)
        story.append(Spacer(1, 20))
    
    # Responses
    if ticket.responses.exists():
        story.append(Paragraph("Support Responses", heading_style))
        
        for response in ticket.responses.filter(is_internal=False):
            response_text = f"<b>{response.author.get_full_name()} ({response.created_at.strftime('%B %d, %Y at %H:%M')})</b><br/><br/>{response.message}"
            story.append(Paragraph(response_text, normal_style))
            story.append(Spacer(1, 12))
    
    # Footer
    story.append(Spacer(1, 30))
    footer_text = f"Generated on: {timezone.now().strftime('%B %d, %Y at %H:%M')}<br/>CSC India Awards Support System"
    story.append(Paragraph(footer_text, ParagraphStyle(
        'Footer',
        parent=styles['Normal'],
        fontSize=8,
        alignment=1,
        textColor=colors.grey
    )))
    
    # Build PDF
    doc.build(story)
    pdf_content = buffer.getvalue()
    buffer.close()
    
    return pdf_content 