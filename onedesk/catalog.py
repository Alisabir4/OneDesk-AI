"""Service catalog. Preparation lists are illustrative until an authority confirms them."""
from dataclasses import dataclass

CATEGORIES = {
    "Visa & Immigration": ("🌍", "Plan visas, residency and immigration requests."),
    "University & Education": ("🎓", "Explore admissions, study options and application materials."),
    "Jobs & Employment": ("💼", "Prepare for job searches and employment applications."),
    "Certificates & Documents": ("📜", "Find the right authority for certificates and records."),
    "Government & Public Services": ("🏛️", "Navigate public services and local administration."),
    "Scholarships & Financial Assistance": ("🏅", "Research funding and prepare education funding requests."),
    "Healthcare & Hospitals": ("🏥", "Prepare for appointments and administrative healthcare services."),
    "Insurance Services": ("☂️", "Understand policy paperwork and claim follow-up."),
    "Training & Certifications": ("📚", "Explore courses, training and professional credentials."),
    "Personal & Digital Services": ("📱", "Handle everyday forms, letters and service requests."),
}

# Each row contains a service, its purpose, preparation items and a concrete first action.
ROWS = {
    "Visa & Immigration": """
Tourist / Visitor Visas|Plan a short visit to another country.|Passport;Travel itinerary;Travel funding evidence|Identify the destination and visit purpose.
Student Visas|Prepare to study in another country.|Passport;Admission offer;Funding evidence|Check the destination's student route and institution requirements.
Work Visas / Work Permits|Explore permission to work abroad.|Passport;Job offer;Employer details|Check the destination's work routes and sponsor rules.
Business Visas|Prepare for a business-related visit.|Passport;Business invitation;Travel plan|Clarify the permitted business activities with the destination authority.
Family / Spouse / Dependent Visas|Explore joining a family member abroad.|Passport;Relationship evidence;Sponsor information|Identify the family route and confirm its eligibility.
Transit Visas|Check whether a transit permission is needed.|Passport;Travel itinerary;Onward ticket|Check the transit country and airport rules for your itinerary.
Permanent Residency|Explore long-term residence options.|Passport;Residence history;Eligibility evidence|Identify the residence pathway before collecting evidence.
Citizenship / Naturalisation|Understand the citizenship application process.|Identity documents;Residence history;Civil records|Check the authority's route-specific eligibility.
Visa Renewals / Extensions|Plan an extension of existing permission.|Passport;Current visa;Residence evidence|Check the current permission and extension window.
Visa Application Tracking|Find the official way to check a submitted visa.|Application reference;Submission date|Use the authority's tracking channel for your application.
Document Checklist and Missing Document Detection|Compare available records with a visa checklist.|Passport;Application checklist|Select the visa route and compare its requested evidence.
Embassy / Consulate Appointment Guidance|Prepare to arrange a consular visit.|Passport;Service details|Find the responsible mission and its appointment instructions.
Visa Refusal / Rejection Explanation and Next Steps|Understand a refusal letter and possible next steps.|Refusal letter;Application summary|Review the reasons and any stated review deadline with a qualified adviser.
""",
    "University & Education": """
University Discovery|Find institutions to investigate.|Study interests;Academic history|Compare institutions using their official admissions pages.
Program / Degree Selection|Compare programs against your goals.|Academic history;Study interests|Review program modules and entry criteria.
Admission Requirements|Understand a program's entry conditions.|Transcripts;Program details|Read the institution's current entry requirements.
Application Process Guidance|Prepare an admission application.|Program details;Academic records|Check the institution's application steps and dates.
Tuition and Cost Information|Plan education expenses.|Program details;Budget|Confirm tuition and living costs with the institution.
Required Documents|Organize admission evidence.|Transcripts;Identity document|Request missing academic records from the issuing institution.
SOP / Personal Statement Guidance|Prepare a personal statement.|Study goals;Experience notes|Read the program's statement prompt before drafting.
Recommendation Letter Guidance|Prepare a request for a referee.|Referee details;Program requirements|Ask a suitable referee about availability and submission instructions.
IELTS / TOEFL / Language Requirements|Check language evidence expectations.|Program details;Language results|Confirm accepted tests and exemptions with the institution.
Application Deadline Reminders|Track a confirmed admission deadline.|Official deadline;Program details|Record the date shown on the institution's page.
Admission Status Tracking|Record progress on a university application.|Application reference;Submission date|Check the institution's portal and record the result yourself.
International Student Guidance|Plan international study administration.|Passport;Admission offer;Funding plan|Check institution and destination requirements separately.
""",
    "Jobs & Employment": """
Job Search|Find vacancies to review.|CV;Role preferences|Browse the employer's official careers page or a clearly labelled job board.
Job Recommendations|Compare roles with your preferences.|CV;Role preferences|List skills and compare them with current vacancy descriptions.
CV / Resume Analysis|Review a CV against a target role.|CV;Job description|Compare evidence of experience with the role requirements.
CV Improvement|Prepare a clearer CV.|CV;Achievement notes|Rewrite experience around specific, truthful outcomes.
Cover Letter Generation|Draft a role-specific cover letter.|CV;Job description|Match relevant experience to the employer's stated needs.
Job Application Guidance|Prepare an employment application.|CV;Job description|Review the employer's application instructions.
Eligibility / Qualification Matching|Compare qualifications with a vacancy.|Qualifications;Job description|Separate required criteria from preferred criteria.
Work Permit Guidance|Understand employment permission steps.|Passport;Job offer|Confirm the destination's official work permission route.
Interview Preparation|Prepare examples and questions.|CV;Job description|Prepare examples of relevant work and questions for the interviewer.
Application Tracking|Record job application progress.|Employer name;Submission date|Record the status reported by the employer.
Employer / Company Information|Research a prospective employer.|Company name;Role details|Review the employer's official site and public filings.
""",
    "Certificates & Documents": """
Birth Certificates|Request or register a birth record.|Birth record;Parent identity documents|Identify the civil registrar for the place of birth.
Death Certificates|Request or register a death record.|Death record;Requester identity|Contact the registrar responsible for the place of death.
Marriage Certificates|Request evidence of a registered marriage.|Marriage record;Identity documents|Identify the marriage registrar and copy request process.
Divorce Certificates|Request a record of a divorce.|Court order;Identity document|Contact the court or civil registry that holds the record.
Police Clearance / Character Certificates|Prepare a police clearance request.|Identity document;Residence history|Confirm the police authority responsible for the request.
Domicile / Residence Certificates|Prepare proof of local residence.|Identity document;Residence evidence|Identify the local authority responsible for residence certificates.
Family Registration Certificates|Request a family registration record.|Family identity details;Civil records|Check the issuing authority's family record procedure.
Identity Documents|Explore an identity document application.|Civil records;Identity evidence|Identify the national identity authority and document type.
Passport-Related Documents|Prepare passport-related evidence.|Identity document;Travel document|Confirm whether you need a new, renewed or replacement passport.
Educational Certificates|Request an educational certificate.|Student record;Identity document|Contact the institution that awarded the qualification.
Degree Verification|Request verification of a degree.|Degree certificate;Institution details|Ask the awarding institution about verification.
Transcript Requests|Obtain academic transcripts.|Student record;Institution details|Contact the registrar for transcript request options.
Document Attestation / Apostille|Understand document authentication steps.|Original document;Destination requirements|Check the destination's required authentication chain.
Lost Document Replacement|Replace a missing official record.|Identity evidence;Document details|Contact the issuing authority about replacement options.
Name / Date-of-Birth Correction|Request a correction to a record.|Existing record;Evidence of correction|Ask the issuing authority about its amendment process.
Document Translation Guidance|Prepare a document for translation.|Original document;Recipient requirements|Confirm the recipient's translation and certification requirements.
""",
    "Government & Public Services": """
National Identity Registration|Prepare a national identity registration.|Civil records;Identity evidence|Identify the national registration authority.
Passport Issuance / Renewal|Prepare a passport application.|Identity document;Previous passport|Confirm first-issue or renewal requirements with the passport authority.
Driving Licence|Prepare a driving licence request.|Identity document;Existing licence|Check the local licensing authority's licence classes.
Vehicle Registration|Prepare vehicle registration paperwork.|Vehicle details;Ownership evidence|Contact the vehicle registration authority.
Tax Registration / Tax Return Guidance|Organize tax registration or filing.|Income records;Tax registration details|Confirm the relevant tax authority and filing period.
Property Registration|Understand property registration steps.|Ownership records;Transaction documents|Consult the local land registry and a qualified adviser.
Land Ownership Records|Request a land record.|Property identifier;Requester details|Identify the land records office responsible for the property.
Birth / Death Registration|Prepare a civil event registration.|Civil event record;Identity documents|Contact the registrar for the event location.
Marriage Registration|Prepare a marriage registration.|Marriage record;Identity documents|Confirm the responsible civil registrar.
Divorce Registration|Understand civil registration after divorce.|Court order;Identity document|Ask the court or registry which registration steps apply.
Voter Registration|Check voter registration procedures.|Identity evidence;Residence details|Consult the election authority for eligibility and deadlines.
Social Security|Explore social security registration or benefits.|Identity document;Employment records|Identify the social security agency and relevant program.
Pension Services|Prepare a pension service request.|Employment history;Pension details|Contact the pension administrator about the relevant benefit.
Government Welfare Programmes|Explore public welfare support.|Household information;Program criteria|Check the administering agency's eligibility guidance.
Financial Assistance Programmes|Research public financial support.|Program details;Eligibility evidence|Identify the program administrator and current application window.
Unemployment Benefits|Explore unemployment support.|Employment history;Program details|Check the benefits agency's eligibility rules.
Housing Assistance|Research public housing support.|Household information;Housing details|Identify the housing program and local authority.
Public Complaints|Prepare a public-service complaint.|Service details;Correspondence|Find the authority's official complaints process.
Government Document Verification|Find the issuing authority's verification process.|Document details;Issuer information|Use the issuer's official verification channel.
Utility-Related Public Services|Prepare a public utility request.|Account details;Service address|Identify the utility provider and requested service.
Government Application Status Tracking|Record a government application update.|Application reference;Submission date|Check the authority's official status channel.
""",
    "Scholarships & Financial Assistance": """
Government Scholarships|Explore public scholarship funding.|Academic records;Program criteria|Review the funding agency's current listings.
University Scholarships|Explore institution-funded awards.|Academic records;Admission details|Check the university's funding office.
International Scholarships|Research funding for study abroad.|Academic records;Study destination|Review the provider's eligibility and destination criteria.
Fully Funded Scholarships|Identify the scope of a funding package.|Award details;Study plan|Confirm which costs the award explicitly covers.
Partially Funded Scholarships|Plan the remaining costs of an award.|Award details;Budget|Compare the award terms with your expected costs.
Merit-Based Scholarships|Prepare evidence of academic achievement.|Transcripts;Achievement records|Check how the provider assesses merit.
Need-Based Scholarships|Explore funding based on financial need.|Program criteria;Financial evidence|Confirm the provider's requested evidence before sharing it.
Research Grants|Prepare a research funding proposal.|Research proposal;Budget|Review the funder's call and submission requirements.
Student Loans|Understand education loan applications.|Provider terms;Study costs|Review official lender terms and seek qualified financial advice if needed.
Education Financial Assistance|Explore education support programs.|Study costs;Program criteria|Identify the administering education agency.
International Exchange Programmes|Prepare an exchange application.|Academic records;Host program details|Check the home and host institutions' exchange requirements.
""",
    "Healthcare & Hospitals": """
Hospital / Clinic Search|Find facilities to contact.|Location;Service needed|Check the facility's official contact information.
Public / Private Healthcare Facilities|Compare facility administration options.|Location;Service needed|Confirm services and booking arrangements directly with each facility.
Doctor / Specialist Appointments|Prepare an appointment request.|Referral if requested;Appointment details|Contact the provider about available appointments.
Medical Appointment Booking Guidance|Understand booking administration.|Provider details;Appointment preference|Check the provider's official booking channel.
Medical Reports / Records Requests|Request copies of medical records.|Identity evidence;Record details|Contact the facility's records office.
Health Insurance Paperwork|Prepare administrative insurance documents.|Policy details;Provider request|Confirm paperwork with the insurer.
Medical Referral Letters|Understand referral administration.|Referring provider details;Appointment details|Ask the referring clinician about the referral process.
Vaccination Records|Request a vaccination record.|Identity evidence;Provider details|Contact the record holder about copy requests.
Medical Certificate Applications|Understand certificate request procedures.|Provider details;Purpose of certificate|Ask a qualified clinician about the applicable process.
Hospital Admission Requirements|Prepare administrative admission details.|Provider instructions;Identity evidence|Confirm admission instructions with the hospital.
Emergency Service Information|Locate official emergency contact information.|Location|If there is immediate danger, contact local emergency services now.
""",
    "Insurance Services": """
Health Insurance|Understand health policy administration.|Policy details;Provider requirements|Review the insurer's current policy information.
Travel Insurance|Compare travel policy paperwork.|Trip details;Policy terms|Confirm coverage and exclusions with the insurer.
Vehicle Insurance|Prepare vehicle policy paperwork.|Vehicle details;Policy terms|Ask the insurer for current documentation requirements.
Life Insurance|Understand policy application steps.|Policy details;Provider requirements|Review the insurer's application terms.
Home Insurance|Prepare property policy information.|Property details;Policy terms|Confirm the property information requested by the insurer.
Student Insurance|Explore student policy requirements.|Study details;Policy terms|Check the institution and insurer's requirements.
Employment Insurance|Understand employment-related coverage.|Employment details;Program terms|Identify the relevant insurer or public program.
Policy Registration / Renewal|Prepare a policy renewal or registration.|Policy reference;Renewal notice|Review the insurer's renewal instructions.
Insurance Claims|Prepare a claim request.|Policy reference;Claim evidence|Check the insurer's claim procedure and evidence list.
Claim Rejection Explanations|Understand a claim decision letter.|Decision letter;Policy terms|Review the stated reasons and formal appeal options.
Missing Document Identification|Compare claim evidence with a checklist.|Claim checklist;Available records|Ask the insurer to confirm any missing items.
Claim Application Tracking|Record a claim's progress.|Claim reference;Submission date|Check the insurer's official status channel.
""",
    "Training & Certifications": """
IT / Computer Courses|Explore computer training options.|Study goals;Course details|Compare course syllabuses and providers.
Office Management|Explore office administration training.|Study goals;Course details|Review the provider's curriculum and entry requirements.
Digital Marketing|Explore marketing training.|Study goals;Course details|Compare course content and assessment methods.
AI Courses|Explore artificial intelligence training.|Study goals;Course details|Check prerequisites and the provider's course outline.
Programming Courses|Explore programming training.|Study goals;Course details|Compare languages, projects and prerequisites.
Language Courses|Explore language study options.|Language goals;Course details|Check placement and enrollment instructions.
Technical / Vocational Training|Explore vocational training pathways.|Study goals;Provider details|Review the training provider's qualifications and entry criteria.
Professional Development|Plan continuing professional learning.|Career goals;Course details|Check whether the relevant professional body recognizes the course.
Online Certifications|Explore online credential options.|Credential details;Provider terms|Verify the issuer and assessment process.
Government-Sponsored Training|Research public training programs.|Program details;Eligibility evidence|Check the responsible agency's current enrollment notice.
Apprenticeship Programmes|Explore work-based training.|CV;Program details|Review employer and training-provider application instructions.
""",
    "Personal & Digital Services": """
Official Letter Explanation|Understand the administrative requests in a letter.|Letter text|Identify the sender, requested action and stated date.
Form Filling Assistance|Prepare information for a form.|Form instructions;Requested details|Read each field and confirm its meaning with the issuer.
Application Writing|Draft a clear service request.|Purpose;Recipient instructions|Outline the request and the evidence the recipient asks for.
Document Translation|Prepare a translation request.|Document text;Recipient requirements|Confirm the language and whether certification is required.
Appointment Scheduling|Find an official booking process.|Service details;Availability|Use the provider's published booking channel.
Utility Bill Guidance|Understand an administrative bill query.|Bill details;Provider contact|Check the provider's explanation and dispute options.
Bank Account Opening Requirements|Prepare to ask a bank about account options.|Identity evidence;Provider requirements|Confirm current account requirements with the bank.
Address Change Registration|Prepare an address update.|Identity evidence;Address evidence|Identify the authority holding the address record.
Name Correction Procedures|Prepare a name correction request.|Existing record;Evidence of correction|Contact the issuer about its amendment process.
Lost Document Reporting|Find the appropriate reporting channel.|Document type;Issuer details|Check the issuer's loss-reporting instructions.
Complaints / Appeals|Prepare a complaint or appeal.|Decision letter;Correspondence|Check the recipient's formal process and stated time limits.
Legal Paperwork Guidance|Understand administrative paperwork.|Document text;Jurisdiction|Consult a qualified legal professional for case-specific advice.
Notary / Document Authentication Guidance|Prepare an authentication request.|Original document;Recipient requirements|Confirm the required notarial or authentication process with the recipient.
"""
}

@dataclass(frozen=True)
class Service:
    id: str
    category: str
    name: str
    purpose: str
    documents: tuple[str, ...]
    first_action: str

def build_catalog():
    result = []
    for category, rows in ROWS.items():
        for line in rows.strip().splitlines():
            name, purpose, docs, action = line.split("|")
            result.append(Service(f"service-{len(result)+1:03}", category, name, purpose,
                                  tuple(docs.split(";")), action))
    return tuple(result)

CATALOG = build_catalog()
BY_ID = {s.id: s for s in CATALOG}
