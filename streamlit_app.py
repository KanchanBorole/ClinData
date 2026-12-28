"""Repository-root entrypoint for Streamlit Community Cloud."""
import runpy

runpy.run_module("app.dashboard", run_name="__main__")
