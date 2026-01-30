# 🚧 Near Miss Data Analysis Dashboard

Interactive **Streamlit dashboard** for analyzing **construction near-miss incidents** with **AI-powered insights** and **dual-mode chatbot**.

## ✨ **Key Features**

### 📊 **12 AI-Enhanced Visualizations**
Each plot includes **local AI-generated insights**:
- **Severity distribution** with high-severity counts
- **Top 10 categories** + prioritization
- **Regional hotspots** with % of total incidents
- **Monthly/weekly trends** with seasonal insights
- **Action causes** (🚨 urgent interventions)
- **Unsafe conditions vs behaviors**
- **Behavior types** + training recommendations
- **LCV analysis** (vehicle safety)
- **High-severity by region/category** (critical focus)

### 💬 **Dual-Mode AI Chatbot**
| Mode | Speed | Intelligence | Cost |
|------|-------|--------------|------|
| 📊 **Local Rules** | ⚡ Instant | Rule-based stats | Free |
| 🧠 **Gemini LLM** | ~2s | Full AI analysis | Gemini API |

**Sample Questions:**
"What causes most accidents?"
"Show high severity trends by region"
"LCV safety analysis?"
"Seasonal patterns?"
"Safety recommendations for top causes"

### 🎛️ **Interactive Controls**
- **Live filters**: Years + Regions (updates ALL plots + chatbot)
- **4 KPIs**: Total incidents, high-severity, regions covered, top cause
- **Responsive design** for desktop/tablet

## 🎯 **Demo Questions**

Local Mode → "Top 3 action causes" → "Cause X: 125 (23.4%)"
Gemini Mode → "Safety recommendations" → "Deep analysis + action plan"


## 🚀 **Quick Setup (2 minutes)**

### **Prerequisites**
```bash
Python 3.8+ | Git | Data file (near_miss.json)
git clone https://github.com/YOUR_USERNAME/near-miss-dashboard.git
cd near-miss-dashboard
pip install -r requirements.txt
LLM_API=your_gemini_api_key_here
data/
└── near_miss.json    # Your near-miss incidents
streamlit run app.py
near-miss-dashboard/
├── app.py                 # 🎯 Main dashboard + chatbot
├── utils.py              # 🔧 Data loader + plotting utilities
├── requirements.txt      # 📦 Dependencies
├── data/                 # 📁 Your data
│   └── near_miss.json
├── .env                 # 🔑 API key (gitignored!)
├── .gitignore           # 🚫 venv/.env exclusions
└── README.md            # 📖 This file
[
  {
    "incident_date": 1640995200000,  // Unix timestamp (ms)
    "severity_level": "3",           // 1-5 scale
    "primary_category": "PPE",       // Slip/Trip, PPE, etc.
    "region": "North",               // Site location
    "action_cause": "No training",   // Root cause
    "unsafe_condition_or_behavior": "Behavior",
    "behavior_type": "Improper PPE",
    "is_lcv": true                  // Light Commercial Vehicle?
  }
]
