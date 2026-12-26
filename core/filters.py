"""Which job titles you get alerts for.

To change what you are alerted about, edit the first two lists below:
WANTED_TITLE_KEYWORDS and EXCLUDED_LEVEL_KEYWORDS. The lists further down drop
roles you never want (managers, interns, sales, hardware and so on).

Matching ignores case and works on whole words; plurals count too. So
"engineer" also matches "Engineers", but "sr" does not match "SRE".
A change applies to jobs found from then on: jobs the bot has already seen are not sent again.
"""

# MOST YEARS OF EXPERIENCE. A job whose page asks for more than this is not alerted: 2 keeps "2+" and
# "2-4 years" and skips "3+". Jobs that do not say, or only prefer more, are kept. None turns it off.
MAX_YEARS_EXPERIENCE = 2

# 1. WANTED TITLES. A job is alerted if its title contains one of these
# (unless its level or role is dropped by the lists below).
WANTED_TITLE_KEYWORDS = (
    # Software engineering
    "software engineer",
    "software engineering",
    "software developer",
    "software development engineer",
    # Any developer: "Java Developer", "MuleSoft Developer". Not "Developer Relations" or
    # "Developer Platform", which are about developers (see core/state.py).
    "developer",
    "sde",
    "swe",
    "full stack",
    "full-stack",
    "fullstack",
    "frontend",
    "front end",
    "front-end",
    "backend",
    "back end",
    "back-end",
    # Mobile
    "android",
    "mobile developer",
    "mobile engineer",
    "ios developer",
    "ios engineer",
    # Forward deployed engineering
    "forward deployed engineer",
    "forward deployed engineering",
    "forward deployed software engineer",
    "forward deployment engineer",
    "fde",
    # AI and ML roles. Plain "AI" is not here: it also matches HR, legal and design jobs.
    "ai engineer",
    "ai engineering",
    "ai developer",
    "ai software",
    "ai research",
    "ai researcher",
    "ai scientist",
    "applied ai",
    "ai/ml",
    "agentic",
    "ai agent",
    "llm",
    "genai",
    "gen ai",
    "generative ai",
    "machine learning",
    "ml engineer",
    "mle",
    "deep learning",
    "applied scientist",
    # Data engineering. Analyst and data scientist jobs need an early-career level (list 2).
    "data engineer",
    # IT and technical support
    "it help desk",
    "help desk",
    "helpdesk",
    "it support",
    "technical support",
    "tech support",
)

# 2. EARLY-CAREER TITLES. A title naming an early-career level is also alerted when it names
# tech work from EARLY_CAREER_ROLE_KEYWORDS: "Junior Data Analyst", "Data Engineer I",
# "Associate, Data Scientist", "Security Engineer - New Grad 2027". Without tech work
# ("Junior Territory Sales Executive", "Food Retail Host (Entry Level)") it is not.
# "Engineer I" and "Analyst 1" count as entry level; "Senior Associate" does not.
EARLY_CAREER_KEYWORDS = (
    "new grad",
    "new graduate",
    "graduate",
    "college grad",
    "university grad",
    "entry level",
    "entry-level",
    "early career",
    "early-career",
    "early in career",
    "early-in-career",
    "junior",
    "jr",
    "associate",
    "level one",  # "Engineer I", "Analyst 1" (see core/state.py)
)
# Plain "engineer" is not here, so "Quality Engineer 1" or "Thermal Engineer - Early Career" are not sent.
EARLY_CAREER_ROLE_KEYWORDS = (
    "software",
    "developer",
    "programmer",
    "sde",
    "swe",
    "data",
    "analytics",
    "business intelligence",
    "business analyst",
    "systems analyst",
    "ai",
    "ml",
    "machine learning",
    "deep learning",
    "it",
    "cyber",
    "cybersecurity",
    "security engineer",
    "cloud",
    "devops",
    "site reliability",
    "sre",
    "systems development engineer",
    "network engineer",
)
# Broad words that count as tech work only next to a clear early-career level, not next to
# "associate": "Early Careers Technology Analyst", but not "Treasury Sales Associate - Technology".
BROAD_EARLY_CAREER_ROLE_KEYWORDS = ("technology",)

# 3. UNWANTED LEVELS. A title naming one of these is dropped, unless it also names an
# early-career level (multi-level posts such as "Software Engineer, New Grad / Senior").
# To get senior jobs too, remove "senior" and "sr".
EXCLUDED_LEVEL_KEYWORDS = (
    "senior",
    "sr",
    "staff",
    "principal",
    "lead",
    "distinguished",
    "fellow",
    "vice president",
    "smts",
    "lmts",
    "pmts",
)

# Levels that keep a multi-level title ("New Grad / Senior"). Not "associate" or "level one":
# "Senior Associate" and "Sr AI Engineer I" are senior.
TARGET_LEVEL_KEYWORDS = tuple(
    level for level in EARLY_CAREER_KEYWORDS if level not in ("associate", "level one")
) + ("amts", "mts")

# A title naming one of these roles is kept even if it also contains a phrase from the
# non-software lists below ("Software Engineer, AI Enablement", "IT Support Specialist",
# "Technical Support Engineer", "Forward Deployed Engineer, Customer Solutions").
# Manager, intern and executive titles are still dropped.
CORE_ROLE_PHRASES = (
    "software engineer",
    "software developer",
    "software development engineer",
    "sde",
    "swe",
    "full stack",
    "full-stack",
    "fullstack",
    "frontend engineer",
    "frontend developer",
    "front end engineer",
    "front end developer",
    "backend engineer",
    "backend developer",
    "back end engineer",
    "back end developer",
    "android engineer",
    "android developer",
    "mobile engineer",
    "mobile developer",
    "ios engineer",
    "ios developer",
    "forward deployed engineer",
    "forward deployed software engineer",
    "forward deployment engineer",
    "it support",
    "it help desk",
    "help desk",
    "helpdesk",
    "technical support",
    "tech support",
)

# People managers and internships. Any match drops the title.
NON_IC_TITLE_PHRASES = (
    "manager",
    "mgr",
    "director",
    "dir",
    "supervisor",
    "tpm",
    "head of",
    "leader",
    "intern",
    "internship",
    "co-op",
)

# Executive titles. Kept separate because Goldman Sachs uses "Vice President"
# as a senior IC level.
EXECUTIVE_TITLE_PHRASES = (
    "vice president",
    "vp",
)

# Engineering-sounding roles that are not software engineering. Any match drops the title.
NON_SOFTWARE_ROLE_PHRASES = (
    "sales engineer",
    "solutions engineer",
    "solution engineer",
    "solution engineering",
    "technical solutions",
    "implementation engineer",
    "partner engineer",
    "developer advocate",
    # "Developers" who do not write software.
    "business developer",
    "bus developer",
    "content developer",
    "curriculum developer",
    "course developer",
    "training developer",
    "cmf developer",
    "gtm",
    "marketing engineer",
    "enablement",
    "customer engineer",
    "field engineer",
    "field application",
    "support engineer",
    "content engineer",
    "solutions architect",
    "solution architect",
    "consultant",
    "specialist",
    "technician",
    "sourcer",
    "recruiter",
    "field service",
    "technologist",
    "contractor",
    "administrative",
    "business partner",
    # Researchers and scientists outside software, data, ML and AI.
    "ux researcher",
    "ux research",
    "ux quantitative researcher",
    "user researcher",
    "experience researcher",
    "design researcher",
    "qualitative",
    "mixed methods",
    "market research",
    "sustainability scientist",
    "clinical scientist",
    "chemist",
    # Sales, research-analyst and support titles that only mention "software".
    "sales representative",
    "technology seller",
    "pre-sales",
    "presales",
    "account executive",
    "equity research",
    "finance analyst",
    "technical support",
    "technology support",
    "recruiting researcher",
    "marketing insights",
    "technical marketing",
    # Cisco's customer-facing consulting engineers.
    "consulting engineer",
    "consulting engineering",
)

# Hardware, fab and physical-engineering domains. A match drops the title unless
# it also names software work (SOFTWARE_TITLE_KEYWORDS), so
# "Software Engineer, Hardware Platforms" is kept but "Hardware Engineer" is not.
HARDWARE_DOMAIN_PHRASES = (
    "hardware",
    "electrical",
    "mechanical",
    "thermal",
    "manufacturing",
    "industrial",
    "controls",
    "antenna",
    "broadcast",
    "rf",
    "power engineer",
    "serdes",
    "rtl",
    "asic",
    "silicon",
    "analog",
    "optical",
    "emulation",
    "verification",
    "testability",
    "mixed signal",
    "power and performance",
    "reliability engineer",
    "reliability test",
    "validation",
    "quality & reliability",
    "production quality",
    "regulation",
    "human factors",
    "product design",
    "interactive design",
    "packaging",
    "package design",
    "pcb",
    "layout engineer",
    "assembly",
    "flight test",
    "writing systems",
    "process engineer",
    "process integration",
    "module integration",
    "device integration",
    "equipment",
    "yield",
    "metrology",
    "defect",
    "material",
    "cvd",
    "cmp",
    "etch",
    "implant",
    "diffusion",
    "anneal",
    "amhs",
    "dfm",
    "data center",
    "logistics",
    "fleet",
    "facilities",
    "construction",
    "civil",
    "chemical",
    "physical security",
    "photonic",
    "soc",
    "circuit",
    "process development",
    "audio/visual",
    "audio video",
    # Automotive
    "cae",
    "mechatronics",
    "propulsion",
    "powertrain",
    "driveline",
    "emissions",
    "aftertreatment",
    "subsystem",
    "occupant safety",
    "body exteriors",
    "battery",
    "electronics",
    # Chip design and test
    "design engineer",
    "architecture engineer",
    "product development engineer",
    "applications engineer",
    "cad",
    "signal integrity",
    "dft",
    "atpg",
    "fpga",
    "power analysis",
    "pdk",
    "tfm",
    "density fill",
)

# Words that mark a title as software work despite a hardware-domain phrase.
SOFTWARE_TITLE_KEYWORDS = (
    "software",
    "firmware",
    "sdet",
    "sre",
    "site reliability",
    "network reliability",
    "devops",
    "machine learning",
    "ml",
    "data engineer",
    "full stack",
    "backend",
    "frontend",
    "front end",
    "front-end",
)

NON_SOFTWARE_TITLE_PHRASES = NON_SOFTWARE_ROLE_PHRASES + HARDWARE_DOMAIN_PHRASES

DEFAULT_EXCLUDED_TITLE_PHRASES = NON_IC_TITLE_PHRASES + EXECUTIVE_TITLE_PHRASES + NON_SOFTWARE_TITLE_PHRASES
