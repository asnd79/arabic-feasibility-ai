# Arabic Feasibility AI

Open-source starter for simple feasibility-study calculations, with Arabic and English interface support.

## Features
- Monthly and annual operating profit
- Annual ROI
- Simple payback period
- NPV using equal annual operating cash flows
- IRR using a numerical bisection method
- Arabic / English interface

## Run locally

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS / Linux:
source .venv/bin/activate

pip install -r requirements.txt
streamlit run app.py
```

## Important limitations
This is an educational prototype, not a complete feasibility-study system. It assumes constant annual operating profit and excludes taxes, financing, depreciation, working capital, and salvage value. Outputs depend entirely on user inputs and should be reviewed before investment decisions.

## Contributing
Please open an issue before major changes. Pull requests should include a clear description and, where relevant, tests or screenshots.

## License
MIT
