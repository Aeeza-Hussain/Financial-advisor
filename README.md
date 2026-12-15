# Financial Advisor AI 🚀

![Python Version](https://img.shields.io/badge/python-3.10%2B-blue.svg)
![Framework](https://img.shields.io/badge/Framework-Google%20ADK-green.svg)
![Model](https://img.shields.io/badge/AI%20Model-Gemini%203.6%20Flash-orange.svg)
![License](https://img.shields.io/badge/license-MIT-purple.svg)

A multi-agent AI financial advisor built with the **Google Agent Development Kit (ADK)** and powered by **Google Gemini** models.

The system uses a hierarchical agent architecture where a root routing agent delegates queries to specialized sub-agents based on the user's intent.

---

## 🌟 Key Features

- 💰 **Personal Finance Specialist Agent**
  - **Budgeting Calculation**: Compute income vs. expenses breakdown, net savings, and detect overspending.
  - **Debt Payoff Planning**: Multi-debt repayment strategies (**Debt Avalanche** for highest interest rate vs. **Debt Snowball** for smallest balance first) with accurate multi-debt schedules.
  - **Savings Goal Tracking**: Target tracking, completion percentage, and required monthly contributions.
  - **Cash Flow Forecasting**: Projections of future balance trajectories over customizable monthly horizons.

- 📈 **Market Insights Specialist Agent**
  - **Real-Time Web Search**: Powered by DuckDuckGo search integration.
  - **Market & Economic News**: Fetch live stock market updates, economic trends, and market analysis.

- 🧠 **Root Financial Advisor Agent**
  - Intelligent intent classification and dynamic query routing between specialist agents.

---

## 🏗️ Architecture & Project Structure

```
financial_advisor/
├── financial_advisor/          # Main package directory
│   ├── __init__.py            # Package initialization & ADK module export
│   ├── agent.py               # Agent definitions (Root & Specialist agents)
│   ├── config.py              # Centralized environment configuration (Pydantic Settings)
│   ├── exceptions.py          # Custom domain exceptions
│   ├── logging_config.py      # Standardized logging setup
│   ├── prompts.py             # System instructions & prompt templates
│   ├── schemas.py             # Pydantic data schemas & request validation
│   ├── services.py            # Business logic (Budget, Debt, Goal, Forecast services)
│   ├── tools.py               # Agent tool implementations
│   └── utils.py               # Utility functions
├── tests/                      # Unit test suite
│   ├── __init__.py
│   └── test_services.py       # Pure logic unit tests (9 tests passing)
├── app.py                      # Streamlit chat UI for testing the agent
├── .env.example                # Template environment variable configuration
├── .gitignore                 # Git ignore configuration
├── pytest.ini                 # Pytest configuration
└── requirements.txt           # Project dependencies
```

---

## 🚀 Getting Started

### Prerequisites

- **Python 3.10+**
- **Google Gemini API Key** (Free tier available via [Google AI Studio](https://aistudio.google.com/))

### Installation

1. **Clone the Repository:**
   ```bash
   git clone https://github.com/Aeeza-Hussain/Financial-advisor.git
   cd Financial-advisor
   ```

2. **Set Up Virtual Environment:**
   ```bash
   python -m venv venv
   # On Windows (PowerShell):
   .\venv\Scripts\Activate.ps1
   # On Linux/macOS:
   source venv/bin/activate
   ```

3. **Install Dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure Environment Variables:**
   Copy `.env.example` to `.env` and insert your Gemini API key:
   ```bash
   cp .env.example .env
   ```
   Edit `.env`:
   ```env
   GOOGLE_API_KEY=your_actual_gemini_api_key_here
   MODEL_NAME=gemini-3.5-flash
   MARKET_MODEL_NAME=gemini-3.5-flash
   ENVIRONMENT=development
   LOG_LEVEL=INFO
   ```

---

## 💻 Running the Application

You can test and interact with the agent using the **Streamlit UI** or the **Google ADK CLI** from the root project directory:

- **Run Streamlit UI (Recommended for local testing):**
  ```bash
  streamlit run app.py
  ```

- **Run ADK Web Interface:**
  ```bash
  adk web
  ```

- **Run CLI Agent:**
  ```bash
  adk run financial_advisor
  ```

---

## 🧪 Running Tests

Run the full unit test suite using `pytest`:

```bash
pytest
```

All 9 unit tests cover budget calculation, debt payoff strategies (avalanche & snowball), interest coverage checks, goal progress, and cash flow forecasting.

---

## 📄 License

Distributed under the MIT License.
