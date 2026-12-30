import re

SKILLS = {
    # Languages
    "Python": ["python"],
    "SQL": ["sql"],
    "Java": ["java"],
    "JavaScript": ["javascript"],
    "TypeScript": ["typescript"],
    "C++": ["c++"],
    "C#": ["c#", ".net", "dotnet", "asp.net"],
    "Go": ["golang"],
    "Kotlin": ["kotlin"],
    "Swift": ["swift", "swiftui"],
    "PHP": ["php"],
    "Ruby": ["ruby", "ruby on rails"],
    "Scala": ["scala"],
    "Rust": ["rust"],
    "MATLAB": ["matlab"],
    "Bash": ["bash", "shell scripting"],
    "PowerShell": ["powershell"],

    # Machine learning
    "Machine Learning": ["machine learning", "ml"],
    "Deep Learning": ["deep learning", "dl"],
    "PyTorch": ["pytorch", "torch"],
    "TensorFlow": ["tensorflow"],
    "Keras": ["keras"],
    "scikit-learn": ["scikit-learn", "scikit learn", "sklearn"],
    "XGBoost": ["xgboost"],
    "LightGBM": ["lightgbm"],
    "pandas": ["pandas"],
    "NumPy": ["numpy"],
    "Hugging Face": ["hugging face", "huggingface"],
    "NLP": ["nlp", "natural language processing"],
    "Computer Vision": ["computer vision"],
    "Speech Recognition": ["speech recognition", "asr"],
    "Reinforcement Learning": ["reinforcement learning"],
    "Statistics": ["statistics", "statistical"],
    "A/B Testing": ["a/b testing", "a/b test", "a/b tests"],

    # LLMs and agents
    "LLM": ["llm", "llms", "large language model", "large language models"],
    "RAG": ["rag", "retrieval-augmented generation", "retrieval augmented generation"],
    "LangChain": ["langchain"],
    "LangGraph": ["langgraph"],
    "LlamaIndex": ["llamaindex", "llama index"],
    "Prompt Engineering": ["prompt engineering", "prompting", "prompt design"],
    "Fine-tuning": ["fine-tuning", "fine tuning", "finetuning", "fine-tuned", "fine-tune", "lora", "peft"],
    "AI Agents": ["ai agent", "ai agents", "agentic", "llm agents", "multi-agent", "agent frameworks"],
    "Vector Databases": ["vector database", "vector databases", "vector db", "pinecone", "chromadb", "pgvector", "weaviate", "faiss"],
    "Embeddings": ["embedding", "embeddings", "sentence-transformers", "sentence transformers"],
    "LLM Evaluation": ["evals", "llm evaluation", "model evaluation"],
    "RLHF": ["rlhf"],

    # MLOps, cloud and DevOps
    "Docker": ["docker"],
    "Kubernetes": ["kubernetes", "k8s"],
    "AWS": ["aws", "amazon web services"],
    "GCP": ["gcp", "google cloud"],
    "Azure": ["azure"],
    "MLflow": ["mlflow"],
    "Airflow": ["airflow"],
    "Spark": ["spark", "pyspark"],
    "Kafka": ["kafka"],
    "Terraform": ["terraform"],
    "Ansible": ["ansible"],
    "Jenkins": ["jenkins"],
    "GitHub Actions": ["github actions"],
    "Helm": ["helm chart", "helm charts"],
    "CI/CD": ["ci/cd", "cicd", "continuous integration"],
    "Monitoring": ["prometheus", "grafana", "datadog", "observability"],
    "Git": ["git", "github"],
    "Linux": ["linux"],
    "Microservices": ["microservices", "microservice"],
    "System Design": ["system design", "distributed systems"],

    # APIs and web
    "FastAPI": ["fastapi"],
    "Flask": ["flask"],
    "Django": ["django"],
    "Spring Boot": ["spring boot", "spring framework"],
    "REST APIs": ["rest api", "rest apis", "restful"],
    "GraphQL": ["graphql"],
    "Streamlit": ["streamlit"],
    "HTML": ["html", "html5"],
    "CSS": ["css", "css3", "tailwind", "sass"],
    "React": ["react", "react.js", "reactjs"],
    "Angular": ["angular"],
    "Vue": ["vue", "vue.js", "vuejs"],
    "Next.js": ["next.js", "nextjs"],
    "Node.js": ["node.js", "nodejs"],

    # Mobile, embedded and games
    "iOS": ["ios"],
    "Android": ["android"],
    "Flutter": ["flutter"],
    "React Native": ["react native"],
    "Embedded Systems": ["embedded systems", "embedded software", "firmware"],
    "RTOS": ["rtos", "real-time operating system"],
    "Microcontrollers": ["microcontroller", "microcontrollers", "arduino", "stm32"],
    "Unity": ["unity3d", "unity engine", "unity game"],
    "Unreal Engine": ["unreal engine", "unreal"],
    "Game Development": ["game development", "game developer", "gameplay"],

    # Data
    "PostgreSQL": ["postgresql", "postgres"],
    "MySQL": ["mysql"],
    "MongoDB": ["mongodb"],
    "Redis": ["redis"],
    "Oracle": ["oracle database", "oracle db", "pl/sql"],
    "SQL Server": ["sql server", "mssql", "t-sql"],
    "Elasticsearch": ["elasticsearch", "opensearch"],
    "Snowflake": ["snowflake"],
    "dbt": ["dbt"],
    "ETL": ["etl", "data pipeline", "data pipelines"],
    "Data Modeling": ["data modeling", "data modelling"],
    "Database Administration": ["database administration", "backup and recovery", "query tuning"],
    "Tableau": ["tableau"],
    "Power BI": ["power bi"],
    "Looker": ["looker"],
    "Excel": ["microsoft excel", "ms excel", "advanced excel", "pivot tables", "vlookup"],

    # Security
    "Cybersecurity": ["cybersecurity", "cyber security", "information security", "infosec"],
    "Penetration Testing": ["penetration testing", "pen testing", "pentest", "pentesting", "ethical hacking"],
    "SIEM": ["siem", "splunk", "security monitoring"],
    "Incident Response": ["incident response"],
    "Network Security": ["network security", "firewall", "firewalls", "ids/ips"],
    "IAM": ["identity and access management", "iam", "okta"],
    "Vulnerability Management": ["vulnerability management", "vulnerability assessment", "vulnerability scanning"],
    "OWASP": ["owasp", "application security", "appsec"],

    # Networks, systems and IT support
    "Networking": ["tcp/ip", "computer networking", "network engineering", "routing and switching", "bgp", "ospf", "lan/wan"],
    "Cisco": ["cisco", "ccna", "ccnp"],
    "DNS": ["dns", "dhcp"],
    "Virtualization": ["vmware", "virtualization", "hyper-v"],
    "Windows Server": ["windows server"],
    "Active Directory": ["active directory"],
    "IT Support": ["it support", "help desk", "helpdesk", "desktop support", "technical support"],
    "Troubleshooting": ["troubleshooting", "troubleshoot"],
    "ServiceNow": ["servicenow", "ticketing system"],

    # Testing and quality
    "Test Automation": ["test automation", "automated testing", "automation testing"],
    "Selenium": ["selenium"],
    "Cypress": ["cypress"],
    "Playwright": ["playwright"],
    "Unit Testing": ["unit testing", "unit tests", "pytest", "junit", "jest"],
    "Manual Testing": ["manual testing", "test cases", "test plans"],

    # Product, design and business
    "Product Management": ["product management", "product roadmap", "product strategy"],
    "Agile": ["agile"],
    "Scrum": ["scrum"],
    "Jira": ["jira"],
    "Stakeholder Management": ["stakeholder management", "cross-functional"],
    "Requirements Gathering": ["requirements gathering", "business requirements", "user stories"],
    "UX Design": ["ux design", "ui design", "user experience", "ux/ui", "ui/ux", "interaction design"],
    "Figma": ["figma"],
    "User Research": ["user research", "usability testing"],
    "Wireframing": ["wireframe", "wireframes", "wireframing", "prototyping"],
    "Technical Writing": ["technical writing", "api documentation", "developer documentation"],
    "Solutions Architecture": ["solutions architecture", "solution architecture", "solution design"],
}


def find_skills(text):
    text_small = text.lower()
    found = set()

    for skill, nicknames in SKILLS.items():
        for nickname in nicknames:
            pattern = r"(?<![a-z0-9])" + re.escape(nickname) + r"(?![a-z0-9])"
            if re.search(pattern, text_small):
                found.add(skill)
                break

    return found


def match_resume_to_job(resume_text, job_text):
    job_skills = find_skills(job_text)
    resume_skills = find_skills(resume_text)

    found = sorted(job_skills & resume_skills)
    missing = sorted(job_skills - resume_skills)

    if len(job_skills) == 0:
        score = 0
    else:
        score = round(len(found) / len(job_skills) * 100)

    if len(job_skills) < 3:
        confidence = "low"
    else:
        confidence = "ok"

    return {
        "match_percent": score,
        "skills_job_wants": len(job_skills),
        "found_in_resume": found,
        "missing_from_resume": missing,
        "confidence": confidence,
    }