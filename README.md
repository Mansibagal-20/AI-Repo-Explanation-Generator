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
├── evals/
│   ├── score.py
│   ├── labels.csv
│   ├── tricky.py
│   ├── tricky_names.json
│   └── test_score.py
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

## Technology Detection Accuracy

I tested the technology detector on 5 of my own repositories, using a hand-checked list of 44 technologies declared in their dependency files.

| | Before | After |
|---|---|---|
| Found, of the 16 technologies the detector has a signature for | 2 | **14** |
| Found, of all 44 | 2 | **14** |

Two fixes made the difference: dependency files such as `requirements.txt` and `pom.xml` were being filtered out before the detector saw them, and file names are now matched in any case.

**Known limits**

- **28 of the 44 technologies have no signature**, so they can never be detected. Examples: pandas, PySpark, scikit-learn, ASP.NET Core.
- **All 15 tricky names are detected wrongly.** The detector looks for keywords anywhere in the text, so `preact` is reported as React and `i18next` as Next.js. These names were chosen to be hard, so they show the weakness, not how often it happens.
- The 2 remaining misses are both declared in a `.csproj` file, which the detector does not read.

Run the tests (no API key needed):

```bash
python evals/score.py --clone
python evals/score.py
python evals/tricky.py
```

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
