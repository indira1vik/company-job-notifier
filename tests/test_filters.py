"""Title filters: the wanted titles in core/filters.py, real titles from the job sites."""

import pytest

from core import config
from core.state import passes_title_filters

KEEP = [
    "Software Engineer",
    "Software Engineer II",
    "Software Engineer, New Grad",
    "New Grad 2027 - Software Engineer",
    "Software Engineer, New Grad / Senior",
    "Junior Frontend Developer",
    # Any developer
    "Java Developer",
    "Application Developer-Java & Web Technologies",
    "Salesforce Developer & Administrator, Ads Services",
    "Software Engineer, Developer Experience",
    "iOS Developer Tools Engineer \u2013 Car Experience",
    "Machine Learning Engineer, Developer Platform",
    "Jr. Software Developer",
    "Front-End Engineer",
    "Backend Engineer (Python)",
    "Full-Stack Developer",
    "Full Stack AI Engineer",
    "FullStack - Mid Market",
    "Android Engineer",
    "SDE I",
    "SWE2: AI Builder",
    "Software Development Engineer, AWS",
    "Associate - Software Engineering",
    "Software Engineer III- Python / AWS / AI Enablement",
    "Software Enginner - Parameters & Experimentation",
    "IT Help Desk Technician",
    "IT Support Specialist",
    "Help Desk Analyst",
    "Member of Technical Staff, Software Engineer",
    # Mobile, FDE, AI and support
    "Mobile Engineer 4 (Android, Kotlin, JetPack Compose)",
    "iOS Engineer, WhatsApp",
    "Forward Deployed Engineer - Finance",
    "Forward Deployed Engineer (FDE) - Public Sector",
    "AI Engineer - GenAI",
    "Machine Learning Engineer II - AV Labs",
    "Software Development Engineer, AWS Agentic AI",
    "Applied Scientist, RL post-training, AWS",
    "Technical Support Engineer",
    "IT Helpdesk Specialist II",
    # Data engineering
    "Data Engineer",
    "Data Engineer II, DSP Analytics",
    # Early-career tech and junior data roles
    "Junior Data Analyst",
    "Data Engineer I",
    "Engineer I, Data Engineering",
    "Associate, Data Scientist",
    "2027 University Graduate - Data Engineer",
    "Entry Level Back End Developer 2026",
    "Security Engineer, 2027 Graduate U.S.",
    "Systems Development Engineer, Early Career \u2013 2027 (US)",
    "Network Engineer - Infrastructure Services, IS&T Early Career",
    "Early in Career - AI Test Engineer",
    "Early Careers Technology Analyst",
    "Early Careers Program - Technology",
    "Early-Career Data Analyst",
    "Early-Careers Technology Analyst",
    "Early in Careers - Data Analyst",
    "Early-in-Career Network Engineer",
]

DROP = [
    # Not software developers
    "Tech Business Developer III - AMZ10365249",
    "Business Developer (Sales) - Early Career - 2027, Amazon Shipping",
    "Developer Relations Engineer",
    "Product Engineer, Developer Platform",
    "Executive Assistant, Developer and Performance Technology",
    "Curriculum Developer",
    "Senior Java Developer",
    # Levels above early career
    "Senior Software Engineer",
    "Sr. Software Engineer",
    "Sr Embedded SDE III, Hardware Engineering Services",
    "Staff Software Engineer",
    "Principal Backend Developer \u2013 Clinical Applications",
    "Lead Android Engineer",
    "Software Engineering Technical Leader",
    "Senior Member of Technical Staff, Software Engineer",
    # Roles not in the wanted list
    "Data Scientist",
    "Data Analyst",
    "Senior Data Engineer",
    "Data Engineering Manager",
    "Staff Site Reliability Engineer (Hybrid)",
    "Product Manager, Data Platform",
    # Managers, interns, executives, sales, hardware
    "Software Engineering Manager",
    "IT Support Manager",
    "Director, Software Engineering",
    "Software Engineering Intern",
    "NVIDIA 2027 Internships: Software Engineering",
    "Vice President, Product and Software Security",
    "OD Software Sales Representative- Federal Civilian",
    "Hardware Engineer, AI Accelerator Module Design",
    "Data Center Technician",
    # Senior despite a junior-looking word
    "Sr AI Engineer I - Enterprise Architecture",
    "Senior Associate, Data Scientist -  Consumer Credit Risk Models and Data",
    "Principal Associate, Data Scientist - LLM Customization Team",
    "Senior Technology Vendor Associate - IT Labor",
    # Early career, but not tech work
    "Junior Territory Sales Executive",
    "Early Career Recruiter",
    "Treasury Sales Associate - Technology and Disruptive Commerce",
    "Technology Seller \u2013 Entry Level Sales Program 2027",
    "Senior Network Engineer",
    "Food Retail Host/Hostess (Entry Level) - Full Time, $29.15/Hour",
    "Business Development Associate (Early Career)",
    "J.P. Morgan Wealth Management \u2013 Private Client Advisor - Seattle, WA (Martin Luther King Jr)",
    "Quality Engineer 1",
    "Thermal Firmware Integration Engineer - Early Career Program, Advanced EV",
    # "AI" alone is not enough
    "HRBP, Ads Ranking AI Relevance",
    "Commercial Counsel, AI Content Acquisition",
    "S8 - C Zone Advisory AI Data Specialist (FDE Unit)",
]


@pytest.fixture(scope="module")
def runtime_config():
    return config.get_company_runtime("microsoft")


@pytest.mark.parametrize("title", KEEP)
def test_keeps_target_roles(runtime_config, title):
    assert passes_title_filters(title, runtime_config)


@pytest.mark.parametrize("title", DROP)
def test_drops_other_roles(runtime_config, title):
    assert not passes_title_filters(title, runtime_config)


def test_goldman_levels():
    goldman = config.get_company_runtime("goldman-sachs")
    assert passes_title_filters("Associate - Software Engineering", goldman)
    assert not passes_title_filters("Software Engineer, Vice President", goldman)
