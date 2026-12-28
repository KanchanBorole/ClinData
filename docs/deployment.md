# Deployment

Leave CLINDATA_MODE unset or set it to demo for hosting. Leave CLINDATA_OUTPUT unset. The bundled demo initializes under runtime/demo without any local data paths. Choose Python 3.12. Local mode requires a separately processed database and is not intended for this public demo.

## Recommended

Streamlit Community Cloud hosts the dashboard directly from GitHub. Select `streamlit_app.py` as the entrypoint and use the repository's `requirements.txt`. The demo initializes from `demo_data/` on first launch. No official CSV files or external services are needed.

Community Cloud uses shared resources and may hibernate inactive apps. Its local filesystem should be treated as disposable. The dashboard is the hosted deliverable. The FastAPI service is run separately.

## Alternatives

Hugging Face Spaces supports Streamlit through the Docker SDK. Its built-in Streamlit SDK is deprecated. A Docker Space would need a container listening on the configured app port. Free availability and compute limits depend on the account and current plan.

Render can run a Python web service, including the API. Free services can spin down and their filesystem changes do not persist across restarts or redeploys. For an API demo, create a Web Service with build command `pip install -r requirements.txt` and start command `uvicorn app.api:app --host 0.0.0.0 --port $PORT`. Set the health-check path to `/health`. The service builds the small demo database on startup. Availability and usage limits depend on the current plan.

## References

- [Streamlit deployment](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app)
- [Streamlit limits](https://docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app)
- [Hugging Face Streamlit guidance](https://huggingface.co/docs/hub/spaces-sdks-streamlit)
- [Render free service limits](https://render.com/docs/free)

