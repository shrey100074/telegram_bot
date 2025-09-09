import uuid
from datetime import datetime
import requests
from fpdf import FPDF
import os

def get_address_from_coords(lat, lon, api_key):
    """
    Converts latitude and longitude to a human-readable address using Geoapify API.
   
    """
    url = f"https://api.geoapify.com/v1/geocode/reverse?lat={lat}&lon={lon}&apiKey={api_key}"
    try:
        response = requests.get(url)
        if response.status_code == 200:
            data = response.json()
            return data['features']['properties']['formatted']
        else:
            return "Address not found"
    except Exception as e:
        print(f"Reverse geocoding error: {e}")
        return "Could not fetch address"

def generate_report(user_data, geoapify_api_key):
    """
    Generates a PDF report from the user's submitted data. [10, 12]
    """
    report_id = str(uuid.uuid4()).split('-').upper()
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    address = get_address_from_coords(
        user_data['location'].latitude,
        user_data['location'].longitude,
        geoapify_api_key
    )

    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 16)
   
    # Header
    pdf.cell(0, 10, "Civic Issue Report", 1, 1, 'C')
    pdf.ln(10)

    # Report Details
    pdf.set_font("Helvetica", "", 12)
    pdf.cell(0, 10, f"Report ID: {report_id}", 0, 1)
    pdf.cell(0, 10, f"Timestamp: {timestamp}", 0, 1)
    pdf.cell(0, 10, f"Reported By: {user_data['username']}", 0, 1)
    pdf.cell(0, 10, f"Assigned Department: {user_data['department']}", 0, 1)
    pdf.ln(5)

    # Issue Details
    pdf.set_font("Helvetica", "B", 14)
    pdf.cell(0, 10, "Issue Details", 0, 1)
    pdf.set_font("Helvetica", "", 12)
    pdf.multi_cell(0, 10, f"Title: {user_data['title']}")
    pdf.multi_cell(0, 10, f"Location (Lat/Lon): {user_data['location'].latitude}, {user_data['location'].longitude}")
    pdf.multi_cell(0, 10, f"Address: {address}")
    pdf.ln(10)

    # Add Image
    if 'photo_path' in user_data and os.path.exists(user_data['photo_path']):
        pdf.set_font("Helvetica", "B", 14)
        pdf.cell(0, 10, "Submitted Evidence", 0, 1)
        # Calculate image width to fit the page
        page_width = pdf.w - 2 * pdf.l_margin
        pdf.image(user_data['photo_path'], w=page_width)

    # Save the PDF
    report_filename = f"report_{report_id}.pdf"
    pdf.output(report_filename)
   
    print(f"PDF report generated: {report_filename}")
    return report_filename