import pytest
from unittest.mock import patch
from scripts.dedup import scan_installed_skills, check_duplicates, DedupRecommendation


class TestCheckDuplicates:
    def test_no_installed_skills(self):
        result = check_duplicates(
            {"name": "deploy-vercel", "description": "Deploy apps to Vercel", "technologies": ["vercel", "nextjs"]},
            []
        )
        assert result["recommendation"] == DedupRecommendation.WRITE_NEW

    def test_exact_name_match(self):
        result = check_duplicates(
            {"name": "deploy-vercel", "description": "Deploy apps to Vercel", "technologies": ["vercel"]},
            [{"name": "deploy-vercel", "description": "Deploy to Vercel platform", "path": "/skills/deploy-vercel"}]
        )
        assert result["recommendation"] == DedupRecommendation.NEITHER

    def test_high_overlap_suggests_update(self):
        result = check_duplicates(
            {"name": "deploy-vercel-v2", "description": "Deploy Next.js apps to Vercel with environment variables and custom domains", "technologies": ["vercel", "nextjs"]},
            [{"name": "deploy-vercel", "description": "Deploy Next.js apps to Vercel with CI/CD pipeline", "path": "/skills/deploy-vercel"}]
        )
        assert result["recommendation"] in (DedupRecommendation.UPDATE_EXISTING, DedupRecommendation.BOTH)

    def test_low_overlap_writes_new(self):
        result = check_duplicates(
            {"name": "setup-docker", "description": "Set up Docker containers for development", "technologies": ["docker"]},
            [{"name": "deploy-vercel", "description": "Deploy apps to Vercel", "path": "/skills/deploy-vercel"}]
        )
        assert result["recommendation"] == DedupRecommendation.WRITE_NEW

    def test_scans_multiple_skill_directories(self):
        with patch("scripts.dedup.glob.glob") as mock_glob:
            mock_glob.return_value = []
            scan_installed_skills()
            # Should have been called for each scan path
            assert mock_glob.call_count >= 3
