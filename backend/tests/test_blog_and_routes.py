import os
import json
import pytest

FRONTEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../frontend"))


def test_blog_files_exist():
    """Verify all blog components, listing page, detail dynamic route, and sitemap exist."""
    assert os.path.exists(os.path.join(FRONTEND_DIR, "lib/blog-data.ts"))
    assert os.path.exists(os.path.join(FRONTEND_DIR, "app/blog/page.tsx"))
    assert os.path.exists(os.path.join(FRONTEND_DIR, "app/blog/BlogListClient.tsx"))
    assert os.path.exists(os.path.join(FRONTEND_DIR, "app/blog/[slug]/page.tsx"))
    assert os.path.exists(os.path.join(FRONTEND_DIR, "app/sitemap.ts"))
    assert os.path.exists(os.path.join(FRONTEND_DIR, "app/robots.ts"))


def test_header_and_footer_contain_blog():
    """Verify that global navigation Header and Footer include the Blog link."""
    with open(os.path.join(FRONTEND_DIR, "components/layout/Header.tsx"), "r", encoding="utf-8") as f:
        header_content = f.read()
    assert '"/blog"' in header_content
    assert '"Blog"' in header_content

    with open(os.path.join(FRONTEND_DIR, "components/layout/Footer.tsx"), "r", encoding="utf-8") as f:
        footer_content = f.read()
    assert '"/blog"' in footer_content


def test_supabase_client_helper_exists():
    """Verify frontend Supabase client integration helper exists and handles environment variables."""
    with open(os.path.join(FRONTEND_DIR, "lib/supabase.ts"), "r", encoding="utf-8") as f:
        supabase_lib = f.read()
    assert "NEXT_PUBLIC_SUPABASE_URL" in supabase_lib
    assert "NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY" in supabase_lib
    assert "isSupabaseConfigured" in supabase_lib
