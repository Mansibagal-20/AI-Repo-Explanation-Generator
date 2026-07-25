# AI Repository Explanation Generator

An AI-powered repository analysis tool that generates structured, easy-to-understand documentation for software projects. The application analyses a repository, detects its technology stack, identifies important components, maps relationships, and produces audience-specific explanations for beginners, product teams, and developers.

Built with **Python**, **Streamlit**, and **Groq LLM**, the project combines deterministic code analysis with AI-generated documentation to help users understand unfamiliar codebases more efficiently.

---

## Overview

Understanding an unfamiliar repository is often time-consuming, especially for non-technical stakeholders or new developers.

This application automates repository analysis by generating:

- Project overview
- Technology stack identification
- Architecture explanation
- Important component analysis
- User flow documentation
- Repository structure guide
- Visual architecture diagrams
- Downloadable project documentation

---

## Features

- AI-powered repository explanation
- Technology and framework detection
- Intelligent file importance ranking
- Code relationship mapping
- Architecture and workflow visualization
- Multiple explanation levels (Beginner, Product, Developer)
- Secret detection and redaction
- Downloadable documentation package

---

## Technology Stack

**Frontend**
- Streamlit

**Backend**
- Python

**AI**
- Groq API
- Llama 3.1

**Visualization**
- Mermaid Diagrams

**Analysis**
- Regex-based static code analysis

---

## Project Structure

```text
repo_explainer/
│
├── app.py
├── core/
│   ├── extractor.py
│   ├── pipeline.py
│   ├── tech_detector.py
│   ├── important_files.py
│   ├── relationships.py
│   ├── tutorial_generator.py
│   ├── diagrams.py
│   ├── validator.py
│   ├── secrets.py
│   └── packager.py
│
├── .streamlit/
├── requirements.txt
├── README.md
└── .env.example
```

---

## Installation

Clone the repository

```bash
git clone https://github.com/Mansibagal-20/AI-Repo-Explanation-Generator.git
```

Navigate to the project

```bash
cd AI-Repo-Explanation-Generator
```

Create a virtual environment

```bash
python -m venv venv
```

Activate the environment

**Windows**

```bash
venv\Scripts\activate
```

Install dependencies

```bash
pip install -r requirements.txt
```

Create a `.env` file

```text
GROQ_API_KEY=YOUR_API_KEY
```

Run the application

```bash
streamlit run app.py
```

---

## Workflow

1. Upload a repository ZIP file.
2. Select the preferred explanation level.
3. Analyse the repository.
4. Generate AI-powered documentation.
5. Download the generated report.

---

## Future Enhancements

- Direct GitHub repository integration
- Support for additional programming languages
- Interactive dependency graphs
- Database schema visualization
- PDF export
- Repository comparison

---

---

## Author

**Mansi Bagal**

Computer Science Engineering Student at MIT World Peace University with an interest in Full-Stack Development, Artificial Intelligence, and Software Engineering. Passionate about building practical AI-powered applications and continuously learning modern technologies.

**GitHub:** https://github.com/Mansibagal-20

**LinkedIn:** https://www.linkedin.com/in/mansi-bagal-13b380224/

---

If you found this project helpful, consider giving it a ⭐ on GitHub.
---

## License

This project is intended for educational and portfolio purposes.
