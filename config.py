# Mapping of civic issue categories to their descriptive prompts for the AI model
# and the responsible municipal department.
ISSUE_CATEGORIES = {
    "Roads and Infrastructure": {
        "prompt": "a photo of a pothole, damaged road, or broken pavement",
        "department": "Public Works Department (PWD)"
    },
    "Waste Management": {
        "prompt": "a photo of a pile of garbage, an overflowing dustbin, or litter on the street",
        "department": "Sanitation Department / Solid Waste Management"
    },
    "Water and Drainage": {
        "prompt": "a photo of a waterlogged street, a blocked drain, or sewage overflow",
        "department": "Water Supply and Sewage Board"
    },
    "Streetlights and Electrical": {
        "prompt": "a photo of a broken or non-functional streetlight or exposed electrical wires",
        "department": "Electrical Department"
    },
    "Encroachment and Illegal Construction": {
        "prompt": "a photo of an illegal encroachment on a footpath or unauthorized construction",
        "department": "Town Planning Department"
    }
}

# Extract just the labels and prompts for the classifier
CLASSIFIER_LABELS = list(ISSUE_CATEGORIES.keys())
CLASSIFIER_PROMPTS = [details["prompt"] for details in ISSUE_CATEGORIES.values()]

def get_department_for_issue(issue_label):
    """Returns the responsible department for a given issue label."""
    return ISSUE_CATEGORIES.get(issue_label, {}).get("department", "General Administration")
