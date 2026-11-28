"""Curated skills database: canonical skill -> list of aliases."""
SKILLS = {
    "python": ["python"], "java": ["java"], "c++": ["c++", "cpp"],
    "javascript": ["javascript", "js", "es6"], "typescript": ["typescript", "ts"],
    "sql": ["sql", "t-sql", "pl/sql"], "html": ["html", "html5"], "css": ["css", "css3"],
    "react": ["react", "react.js", "reactjs"], "node.js": ["node.js", "nodejs", "node"],
    "express": ["express", "express.js"], "flask": ["flask"], "django": ["django"],
    "fastapi": ["fastapi"], "spring boot": ["spring boot", "springboot"],
    "mysql": ["mysql"], "postgresql": ["postgresql", "postgres"], "mongodb": ["mongodb", "mongo"],
    "redis": ["redis"], "docker": ["docker"], "kubernetes": ["kubernetes", "k8s"],
    "git": ["git", "github", "gitlab"], "linux": ["linux", "ubuntu"], "aws": ["aws", "amazon web services"],
    "azure": ["azure"], "gcp": ["gcp", "google cloud"], "rest api": ["rest api", "restful", "rest apis", "rest"],
    "socket.io": ["socket.io", "websocket", "websockets"], "tailwind": ["tailwind", "tailwindcss"],
    "machine learning": ["machine learning", "ml"], "deep learning": ["deep learning"],
    "nlp": ["nlp", "natural language processing"], "tensorflow": ["tensorflow"], "pytorch": ["pytorch"],
    "scikit-learn": ["scikit-learn", "sklearn"], "pandas": ["pandas"], "numpy": ["numpy"],
    "data analysis": ["data analysis", "data analytics"], "data visualization": ["data visualization", "matplotlib", "seaborn"],
    "power bi": ["power bi", "powerbi"], "tableau": ["tableau"], "excel": ["excel", "ms excel"],
    "ci/cd": ["ci/cd", "jenkins", "github actions"], "testing": ["unit testing", "pytest", "jest", "selenium"],
    "agile": ["agile", "scrum"], "networking": ["networking", "tcp/ip", "cisco"],
    "cybersecurity": ["cybersecurity", "information security", "penetration testing"],
    "communication": ["communication"], "problem solving": ["problem solving", "problem-solving"],
    "teamwork": ["teamwork", "team player", "collaboration"],
}

def resource_for(skill: str) -> dict:
    q = skill.replace(" ", "+")
    return {
        "skill": skill,
        "video": f"https://www.youtube.com/results?search_query=learn+{q}+full+course",
        "docs": f"https://roadmap.sh/search?q={q}",
    }
