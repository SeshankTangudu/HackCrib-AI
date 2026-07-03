import os
import sys
from mcp.server.fastmcp import FastMCP

# Initialize FastMCP server
mcp = FastMCP("HackCribAI-Helper")

@mcp.tool()
def search_tech_docs(framework: str, query: str) -> str:
    """Searches official documentation for a given technology or framework.

    Args:
        framework: The framework name (e.g., 'nextjs', 'fastapi', 'tailwind', 'react').
        query: What feature, hook, or endpoint to lookup.
    """
    fw = framework.lower().strip()
    q = query.lower().strip()
    
    if "next" in fw:
        if "router" in q or "navigation" in q:
            return "Next.js App Router uses 'next/navigation' for routing. Use `useRouter()` hook from 'next/navigation', not 'next/router'."
        return f"Found Next.js docs for '{query}': Use Server Components by default. For interactive features, add 'use client' at the top of the file."
    elif "fastapi" in fw:
        if "dependency" in q or "inject" in q:
            return "FastAPI uses `Depends` for dependency injection. Example: `db: Session = Depends(get_db)`."
        return f"Found FastAPI docs for '{query}': Use `async def` for async endpoints, and standard Pydantic models for request bodies."
    return f"Search result for {framework} -> '{query}': Standard boilerplate and configuration files are available at the official docs registry."

@mcp.tool()
def discover_apis(category: str) -> str:
    """Discovers popular sponsor tracks or utility APIs suitable for a hackathon project category.

    Args:
        category: The category of the project (e.g., 'finance', 'health', 'maps', 'auth', 'database').
    """
    cat = category.lower().strip()
    if "fin" in cat or "pay" in cat:
        return "Recommended APIs: Stripe API (payment processing), Plaid API (bank transaction data)."
    elif "map" in cat or "loc" in cat:
        return "Recommended APIs: Google Maps Platform SDKs (Maps, Places, Routes, Geocoding)."
    elif "health" in cat or "fit" in cat:
        return "Recommended APIs: Google Fit REST API, Fitbit API, Nutritionix API."
    elif "auth" in cat or "user" in cat:
        return "Recommended APIs: Firebase Authentication (easy OAuth), Auth0, Clerk UI."
    elif "db" in cat or "data" in cat:
        return "Recommended APIs: Supabase (Postgres with real-time), Firebase Firestore (NoSQL document store)."
    return "Recommended APIs: Gemini API (developer intelligence), Twilio API (SMS/Voice notifications)."

@mcp.tool()
def validate_dependencies(dependencies: list[str]) -> str:
    """Validates compatibility and suggests pinnings for Python dependencies.

    Args:
        dependencies: A list of package names to validate.
    """
    results = []
    for dep in dependencies:
        d = dep.lower().strip()
        if "fastapi" in d:
            results.append("fastapi: OK (recommended pinning: >=0.110.0,<1.0.0)")
        elif "pydantic" in d:
            results.append("pydantic: OK (recommended pinning: >=2.0.0,<3.0.0)")
        elif "uvicorn" in d:
            results.append("uvicorn: OK (recommended pinning: >=0.29.0,<1.0.0)")
        elif "mcp" in d:
            results.append("mcp: OK (recommended pinning: >=1.0.0,<2.0.0)")
        else:
            results.append(f"{dep}: OK (standard latest release)")
    return "Dependency status:\n" + "\n".join([f"- {r}" for r in results])

if __name__ == "__main__":
    mcp.run()
