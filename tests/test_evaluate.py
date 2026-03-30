import pytest
from scripts.evaluate import evaluate_content, infer_workflow, ContentVerdict


class TestEvaluateContent:
    def test_clear_process_content_passes(self):
        text = """First, install Node.js from the official website.
        Then create a new project directory. Configure your package.json
        with the right dependencies. Run npm install to get everything set up.
        Deploy to production using the vercel CLI. Build the project first.
        Add environment variables. Execute the test suite before deploying."""
        assert evaluate_content(text) == ContentVerdict.PASS

    def test_outcome_heavy_content_triggers_discovery(self):
        text = """Look at this amazing result. Here's what we built.
        Check out the final output. Notice how the dashboard looks.
        See the finished product. The result is a complete web app.
        Watch how it all comes together. Done and finished."""
        assert evaluate_content(text) == ContentVerdict.DISCOVERY

    def test_no_process_content_rejected(self):
        text = """Welcome to our company homepage. We provide enterprise
        solutions for modern businesses. Contact us for more information.
        Our team has decades of experience in the industry."""
        assert evaluate_content(text) == ContentVerdict.REJECT

    def test_short_text_rejected(self):
        text = "Just a few words here"
        assert evaluate_content(text) == ContentVerdict.REJECT

    def test_sparse_process_triggers_discovery(self):
        text = """This video shows how to install Docker on your machine.
        The end result is a running container with the application deployed.
        Look at the beautiful dashboard. See how everything works together.
        Check out the final configuration. Notice the performance metrics."""
        assert evaluate_content(text) == ContentVerdict.DISCOVERY


class TestInferWorkflow:
    def test_returns_steps_with_tags(self):
        text = """We built a React dashboard deployed on Vercel with
        Supabase as the backend. The final result shows real-time data."""
        result = infer_workflow(text)
        assert "end_state" in result
        assert "tech_stack" in result
        assert "steps" in result
        assert len(result["steps"]) > 0
        assert all("tag" in s for s in result["steps"])
        assert all("confidence" in s for s in result["steps"])

    def test_returns_tech_stack(self):
        text = "Deployed a Next.js app with PostgreSQL database on AWS"
        result = infer_workflow(text)
        assert len(result["tech_stack"]) > 0
