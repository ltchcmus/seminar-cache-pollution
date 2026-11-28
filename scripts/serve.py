"""S4 local HTTP application launcher: one worker, no benchmark driver."""
import argparse

import uvicorn

from cachepol.db import Database, DBConfig
from cachepol.service import ServiceConfig, create_app


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--policy", choices=("lru_all", "lru_twohit", "lfu_all"), default="lru_all")
    parser.add_argument("--budget", type=int, default=2500)
    parser.add_argument("--profile", choices=("fixture", "core"), default="fixture")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    app = create_app(ServiceConfig(policy_name=args.policy, budget_bytes=args.budget, profile=args.profile),
                     database=Database(DBConfig.from_env()))
    uvicorn.run(app, host="127.0.0.1", port=args.port, workers=1, access_log=False, proxy_headers=False)


if __name__ == "__main__":
    main()
