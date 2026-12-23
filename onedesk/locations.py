"""Convenience suggestions. Other regions and cities can be entered."""
REGIONS = {
    "Pakistan": ["Punjab", "Sindh", "Khyber Pakhtunkhwa", "Balochistan", "Islamabad Capital Territory", "Gilgit-Baltistan", "Azad Jammu and Kashmir"],
    "United Kingdom": ["England", "Scotland", "Wales", "Northern Ireland"],
    "United States": ["California", "New York", "Texas", "Florida", "Washington", "Massachusetts"],
    "Canada": ["Ontario", "Quebec", "British Columbia", "Alberta", "Manitoba"],
    "Australia": ["New South Wales", "Victoria", "Queensland", "Western Australia", "South Australia", "Tasmania"],
    "Germany": ["Berlin", "Bavaria", "Hamburg", "North Rhine-Westphalia", "Hesse"],
}
CITY_SUGGESTIONS = {
    ("Pakistan", "Punjab"): ["Lahore", "Rawalpindi", "Faisalabad", "Multan"],
    ("Pakistan", "Sindh"): ["Karachi", "Hyderabad"],
    ("United Kingdom", "England"): ["London", "Manchester", "Birmingham"],
    ("United States", "California"): ["Los Angeles", "San Francisco", "San Diego"],
    ("Canada", "Ontario"): ["Toronto", "Ottawa"],
    ("Germany", "Berlin"): ["Berlin"],
}
