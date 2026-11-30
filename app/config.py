import os

from dotenv import load_dotenv

# .env 파일이 있으면 환경 변수로 읽어 온다. (이미 설정된 환경 변수가 우선)
load_dotenv()


def get_admin_token() -> str | None:
    """관리자 토큰은 코드에 적지 않고 매 요청마다 환경 변수에서 읽는다."""
    return os.getenv("ADMIN_TOKEN") or None
