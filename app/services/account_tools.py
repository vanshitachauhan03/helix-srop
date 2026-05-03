MOCK_BUILDS = {
    "u_demo": [
        {"build_id": "b_103", "status": "failed", "branch": "main"},
        {"build_id": "b_102", "status": "failed", "branch": "release"},
        {"build_id": "b_101", "status": "passed", "branch": "main"},
    ]
}

MOCK_ACCOUNT_STATUS = {
    "u_demo": {"plan": "pro", "status": "active", "region": "ap-south-1"}
}


async def get_recent_builds(user_id: str, limit: int = 3) -> list[dict]:
    return MOCK_BUILDS.get(user_id, [])[:limit]


async def get_account_status(user_id: str) -> dict:
    return MOCK_ACCOUNT_STATUS.get(
        user_id,
        {"plan": "free", "status": "active", "region": "unknown"},
    )