# University feedback desk

A Streamlit portfolio demo for submitting, reviewing and analysing fictional university feedback. Shared student login: 01-123456-001 / Student123. Visitors share this account and can read its submissions. Enter fictional information only.

Install dependencies with `python -m pip install -r requirements.txt` and run `python -m streamlit run app.py`. On first launch the app creates 200 fictional submissions.

On Streamlit Community Cloud select branch `main` and entry point `app.py`. In app secrets set separate string values for `staff_password` and `admin_password`. Locally these keys can go in the ignored file `.streamlit/secrets.toml`. Treat hosted demo data as temporary.

Run `python -m unittest -v test_project test_pages` to check the workflows.
