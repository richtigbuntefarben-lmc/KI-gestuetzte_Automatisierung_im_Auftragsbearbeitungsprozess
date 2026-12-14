# Enterprise AI Integration - Intelligent Order Processing
# # Project Overview
Intelligent Order Processing is an AI-powered prototype that automates order handling for a mid-sized trading company. It reads customer orders from e-mails, PDFs and Excel files and extracts the order data with a locally hosted LLM. Each order is matched against master data and quality-checked:
- error-free orders go straight to an ERP system.
- Unclear cases are routed to an employee for review.
- A dashboard tracks and visualises automation rate and data quality.

The project covers the full lifecycle of the intelligent order processing: process analysis in BPMN, system architecture, database design, LLM integration, workflow automation with n8n, and evaluation against a ground truth.

# # Business Problem
A medium-sized trading company receives customer orders every day in different formats:
- e-mails with unstructured text
- PDF documents
- Excel files

Employees have to read each order, extract the relevant information, check customer data and article numbers against master data, correct errors and finally enter the order manually into the ERP system.

This manual process has several weaknesses:
- **Media discontinuities** – information is transferred by hand from e-mails, PDFs and Excel files into other systems.
- **Duplicate data entry** – the same order data is typed in more than once, first while extracting it and then again in the ERP system.
- **High error rate** – manual reading and typing lead to typos, wrong article assignments and missing information.
- **Time-consuming master data lookup** – customers and articles have to be searched manually in the master data.
- **Long processing times** – every order requires manual effort, regardless of whether it is simple or complex.
- 
# # Proposed Solution
The project develops an AI-supported application that automates the order processing workflow. Incoming orders are processed in six steps:
1. **Import** – orders are read from e-mails, PDF documents and Excel files, checked for valid input and converted into raw data (JSON).
2. **AI extraction** – a local LLM extracts customer, delivery date, delivery location and order items from the raw data.
3. **Data cleansing** – dates, quantities, units and product names are standardised.
4. **Master data matching** – customers and articles are matched against the master data, and prices are taken from it.
5. **Quality check** – the order is checked for completeness, plausibility, duplicates and contradictions.
6. **ERP transfer** – error-free orders are transferred to the ERP system automatically.

**Exceptions are handled by an employee.** If the quality check finds an issue – for example several possible articles or an implausible delivery date – the order is presented to an employee for review. The employee can correct the data and approve or reject the order. Approved orders are checked again before being transferred to the ERP system.

# # Key Features
- **Multi-channel order import** – reads customer orders from e-mails, PDF documents and Excel files and stores the original document for traceability.
- **AI-based data extraction** – a locally hosted LLM (Qwen via Ollama) extracts customer, delivery date, delivery location and order items into a fixed JSON structure.
- **No invented data** – missing information is marked as "not specified" instead of being guessed; customer IDs, article numbers and prices come exclusively from master data.
- **Data cleansing and standardisation** – unified date formats, quantities, units and product names, including correction of obvious typos.
- **Master data matching** – customers and articles are matched even with different spellings or wording, combining fuzzy matching (RapidFuzz) and semantic similarity (Sentence Transformers).
- **Automated quality check** – required fields, plausibility of quantities and dates, duplicates, order amendments and contradictions are checked and documented in an audit log.
- **Human review** – unclear orders are routed to an employee, who can review the original document, correct values, select articles from a candidate list and approve or reject the order.
- **ERP integration** – approved orders are transferred to a simulated ERP system via REST API, with duplicate prevention, error classification and automatic retries.
- **Workflow automation** – the entire process runs automatically with n8n, from incoming order to ERP transfer.
- **Process and quality dashboard** – KPIs such as automation rate, exception rate, lead time and extraction accuracy measured against a ground truth.

# # System Architcture
The system consists of the following main components:

- **n8n** orchestrates the workflow: it detects new orders, calls the Order Service, waits between retry attempts and notifies employees.
- **Order Service** (Python, FastAPI) contains the business logic in separate modules: import, AI extraction, data cleansing, master data matching, quality check, ERP transfer and KPIs.
- **Qwen via Ollama** and **Sentence Transformers** (Hugging Face) run locally – order data never leaves the system.
- **Streamlit** provides the user interface for order review, transfer errors and the dashboard.
- **ERP simulation** (FastAPI) receives orders, validates them and returns an ERP order number.
- **MySQL** stores master data, orders, audit logs and process events in third normal form.

Further documentation (in German):

| Document | Content |
|---|---|
| [architecture.md](docs/architecture.md) | Components, architecture decisions, process flow, status model, data model |
| [interfaces.md](docs/interfaces.md) | Interfaces S1–S6 with endpoints and JSON examples |
| [data-model.png](docs/data-model.png) | Entity relationship diagram |
| [schema.sql](data/schema.sql) | Relational database schema (MySQL 8) |

# # Technology Stack
| Technology | Purpose |
|---|---|
| Python | Application logic |
| Pandas | Data cleansing and transformation |
| pypdf / OpenPyXL | Reading PDF and Excel files |
| MySQL 8 | Master data and order database |
| Qwen via Ollama | Local LLM for information extraction |
| Prompt Engineering | Extraction prompt |
| RapidFuzz | Fuzzy matching of names and articles |
| Hugging Face / Sentence Transformers | Semantic matching of articles |
| JSON | Data exchange |
| FastAPI | REST API of the Order Service and ERP simulation |
| n8n | Workflow automation |
| Streamlit | User interface and dashboard |
| Pytest | Automated tests |
| Camunda Modeler / BPMN | Process modelling |
| Git / GitHub | Version control |
| UCI Online Retail II | Basis for master data and test orders |

# # Installation
# # Demonstration
# # Testing and Evaluatioon
# # Security and Data Privacy
# # Project Team and Contributions
