from skills import find_skills, SKILLS

ROLES = {
    # ---------- AI and machine learning ----------
    "Machine Learning Engineer": {
        "skills": ["Python", "Machine Learning", "Deep Learning", "PyTorch", "scikit-learn",
                   "SQL", "Docker", "MLflow", "AWS", "Kubernetes"],
        "search_words": ["machine learning engineer", "ml engineer"],
    },
    "AI Engineer (LLM Apps)": {
        "skills": ["Python", "LLM", "RAG", "LangChain", "Prompt Engineering", "Vector Databases",
                   "Embeddings", "FastAPI", "Docker", "LLM Evaluation"],
        "search_words": ["ai engineer", "llm engineer", "applied ai", "generative ai"],
    },
    "Agentic AI Engineer": {
        "skills": ["Python", "LLM", "AI Agents", "LangGraph", "LangChain", "RAG",
                   "Prompt Engineering", "LLM Evaluation", "FastAPI", "Docker"],
        "search_words": ["agent", "agentic", "ai engineer"],
    },
    "Data Scientist": {
        "skills": ["Python", "SQL", "Statistics", "Machine Learning", "pandas", "scikit-learn",
                   "A/B Testing", "XGBoost", "Tableau"],
        "search_words": ["data scientist"],
    },
    "MLOps Engineer": {
        "skills": ["Python", "Docker", "Kubernetes", "MLflow", "Airflow", "AWS",
                   "CI/CD", "Terraform", "Linux"],
        "search_words": ["mlops", "ml platform", "machine learning platform"],
    },
    "NLP / Speech Engineer": {
        "skills": ["Python", "NLP", "Speech Recognition", "PyTorch", "Deep Learning",
                   "Hugging Face", "Fine-tuning", "Embeddings"],
        "search_words": ["nlp", "speech", "natural language", "conversational ai"],
    },
    "Computer Vision Engineer": {
        "skills": ["Python", "Computer Vision", "Deep Learning", "PyTorch", "TensorFlow",
                   "C++", "NumPy", "Docker"],
        "search_words": ["computer vision", "perception engineer", "vision engineer"],
    },

    # ---------- Data ----------
    "Data Engineer": {
        "skills": ["Python", "SQL", "Spark", "Airflow", "ETL", "dbt", "Kafka",
                   "Snowflake", "AWS", "PostgreSQL"],
        "search_words": ["data engineer"],
    },
    "Data Analyst": {
        "skills": ["SQL", "Python", "pandas", "Tableau", "Power BI", "Statistics", "A/B Testing"],
        "search_words": ["data analyst"],
    },
    "BI Analyst / Developer": {
        "skills": ["SQL", "Power BI", "Tableau", "Looker", "Excel", "Data Modeling", "ETL", "Snowflake"],
        "search_words": ["business intelligence", "bi analyst", "bi developer", "bi engineer"],
    },
    "Database Administrator": {
        "skills": ["SQL", "PostgreSQL", "MySQL", "SQL Server", "Oracle", "Database Administration",
                   "Linux", "AWS"],
        "search_words": ["database administrator", "dba", "database engineer", "database reliability"],
    },

    # ---------- Software ----------
    "Software Engineer": {
        "skills": ["Python", "Java", "JavaScript", "SQL", "Git", "REST APIs", "System Design",
                   "Docker", "AWS", "Unit Testing"],
        "search_words": ["software engineer", "software developer", "software development engineer"],
    },
    "Frontend Engineer": {
        "skills": ["JavaScript", "TypeScript", "React", "HTML", "CSS", "Next.js", "REST APIs",
                   "GraphQL", "Unit Testing", "Git"],
        "search_words": ["frontend", "front-end", "front end", "ui engineer", "web developer"],
    },
    "Backend Engineer": {
        "skills": ["Python", "Java", "Go", "SQL", "PostgreSQL", "REST APIs", "Microservices",
                   "Docker", "Kubernetes", "Redis"],
        "search_words": ["backend", "back-end", "back end", "server engineer", "api engineer"],
    },
    "Full-Stack Engineer": {
        "skills": ["JavaScript", "TypeScript", "React", "Node.js", "Python", "SQL", "REST APIs",
                   "HTML", "CSS", "Docker"],
        "search_words": ["full stack", "full-stack", "fullstack"],
    },
    "Mobile Developer": {
        "skills": ["iOS", "Android", "Swift", "Kotlin", "React Native", "Flutter", "REST APIs", "Git"],
        "search_words": ["ios engineer", "ios developer", "android engineer", "android developer",
                         "mobile engineer", "mobile developer"],
    },
    "Embedded / Firmware Engineer": {
        "skills": ["C++", "Embedded Systems", "RTOS", "Microcontrollers", "Linux", "Python", "Git"],
        "search_words": ["embedded", "firmware"],
    },
    "Game Developer": {
        "skills": ["C++", "C#", "Unity", "Unreal Engine", "Game Development", "Git"],
        "search_words": ["game developer", "game engineer", "gameplay", "game programmer"],
    },

    # ---------- Cloud, infrastructure and DevOps ----------
    "DevOps Engineer": {
        "skills": ["Linux", "Docker", "Kubernetes", "Terraform", "CI/CD", "AWS", "Ansible",
                   "Jenkins", "Monitoring", "Bash"],
        "search_words": ["devops", "platform engineer", "infrastructure engineer", "build engineer"],
    },
    "Cloud Engineer": {
        "skills": ["AWS", "Azure", "GCP", "Terraform", "Kubernetes", "Docker", "Linux",
                   "Networking", "CI/CD", "Python"],
        "search_words": ["cloud engineer", "cloud architect", "cloud infrastructure", "cloud platform"],
    },
    "Site Reliability Engineer (SRE)": {
        "skills": ["Linux", "Kubernetes", "Monitoring", "Python", "Go", "Terraform", "AWS",
                   "Incident Response", "System Design", "Bash"],
        "search_words": ["site reliability", "sre", "reliability engineer", "production engineer"],
    },
    "Network Engineer": {
        "skills": ["Networking", "Cisco", "DNS", "Network Security", "Linux", "Troubleshooting", "Python"],
        "search_words": ["network engineer", "network administrator", "network architect"],
    },
    "Systems Administrator": {
        "skills": ["Linux", "Windows Server", "Active Directory", "Virtualization", "Bash",
                   "PowerShell", "DNS", "Troubleshooting"],
        "search_words": ["systems administrator", "system administrator", "sysadmin",
                         "systems engineer", "it infrastructure"],
    },

    # ---------- Security ----------
    "Cybersecurity Analyst": {
        "skills": ["Cybersecurity", "SIEM", "Incident Response", "Network Security",
                   "Vulnerability Management", "Linux", "Python"],
        "search_words": ["security analyst", "soc analyst", "cybersecurity", "cyber security",
                         "threat detection", "threat intelligence"],
    },
    "Security Engineer": {
        "skills": ["Cybersecurity", "OWASP", "Penetration Testing", "IAM", "AWS",
                   "Network Security", "Python", "Kubernetes", "Vulnerability Management"],
        "search_words": ["security engineer", "application security", "appsec", "product security",
                         "infrastructure security", "penetration tester"],
    },

    # ---------- Quality ----------
    "QA / Test Automation Engineer": {
        "skills": ["Test Automation", "Selenium", "Cypress", "Playwright", "Unit Testing",
                   "Manual Testing", "Python", "Java", "CI/CD", "Jira"],
        "search_words": ["qa", "quality assurance", "quality engineer", "test engineer", "sdet",
                         "test automation"],
    },

    # ---------- Product, design and business ----------
    "Product Manager": {
        "skills": ["Product Management", "Agile", "Scrum", "Jira", "Stakeholder Management",
                   "Requirements Gathering", "SQL", "A/B Testing", "User Research"],
        "search_words": ["product manager", "product owner"],
    },
    "Technical Program Manager": {
        "skills": ["Agile", "Scrum", "Jira", "Stakeholder Management", "System Design",
                   "Requirements Gathering"],
        "search_words": ["technical program manager", "program manager", "tpm"],
    },
    "UX / UI Designer": {
        "skills": ["UX Design", "Figma", "User Research", "Wireframing", "HTML", "CSS"],
        "search_words": ["ux designer", "ui designer", "product designer", "ux researcher",
                         "interaction designer", "visual designer"],
    },
    "Business Analyst": {
        "skills": ["Requirements Gathering", "SQL", "Excel", "Stakeholder Management", "Agile",
                   "Jira", "Tableau", "Power BI"],
        "search_words": ["business analyst", "business systems analyst"],
    },

    # ---------- Support and customer-facing tech ----------
    "IT Support / Help Desk": {
        "skills": ["IT Support", "Troubleshooting", "Windows Server", "Active Directory",
                   "Networking", "ServiceNow", "DNS"],
        "search_words": ["it support", "help desk", "helpdesk", "desktop support", "it specialist",
                         "it technician", "support engineer"],
    },
    "Solutions Architect / Engineer": {
        "skills": ["Solutions Architecture", "AWS", "Azure", "GCP", "System Design", "REST APIs",
                   "Python", "Stakeholder Management"],
        "search_words": ["solutions architect", "solution architect", "solutions engineer",
                         "sales engineer", "forward deployed"],
    },
    "Technical Writer": {
        "skills": ["Technical Writing", "Git", "REST APIs", "HTML", "Python"],
        "search_words": ["technical writer", "documentation engineer", "developer documentation"],
    },
}


def suggest_roles(resume_text, top_n=3):
    my_skills = find_skills(resume_text)
    suggestions = []

    for role, info in ROLES.items():
        role_skills = set(info["skills"])
        have = sorted(role_skills & my_skills)
        to_learn = sorted(role_skills - my_skills)
        score = round(len(have) / len(role_skills) * 100)

        suggestions.append({
            "role": role,
            "score": score,
            "have": have,
            "to_learn": to_learn,
            "search_words": info["search_words"],
        })

    suggestions.sort(key=lambda s: s["score"], reverse=True)
    return suggestions[:top_n]


def check_role_skills():
    problems = []
    for role, info in ROLES.items():
        for skill in info["skills"]:
            if skill not in SKILLS:
                problems.append(f"{role}: '{skill}' is not in SKILLS")
    return problems