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
]

DROP = [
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
    "Machine Learning Engineer",
    "Data Engineer II, DSP Analytics",
    "Staff Site Reliability Engineer (Hybrid)",
    "Product Manager, Data Platform",
    "Technical Support Engineer",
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
