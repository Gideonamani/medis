"""Resolve on trusted main. PR metadata comes from GitHub, never from a build artifact."""
import json
import os
import re
from pathlib import Path
from urllib.request import Request, urlopen

from review import REPO, Review


def select(event, lookup, run, attempt):
    if "workflow_run" in event:
        ci = event["workflow_run"]
        prs = ci["pull_requests"]
        if ci["event"] != "pull_request" or len(prs) != 1:
            return None
        pr = lookup(prs[0]["number"])
        if "engineering-preview" not in {label["name"] for label in pr["labels"]}:
            return None
        sha, target, mode = ci["head_sha"], "pa24", "static"
    else:
        inputs = event["inputs"]
        pr = lookup(int(inputs["pr"]))
        sha, target, mode = inputs["sha"], inputs["target"], inputs["mode"]
    review = Review.parse(f"/review/{pr['number']}/{sha}/{target}/{mode}/{run}/{attempt}/")
    review.check_pr(pr)
    return review


def lookup(number):
    req = Request(f"https://api.github.com/repos/{REPO}/pulls/{number}",
                  headers={"Authorization": "Bearer " + os.environ["GH_TOKEN"]})
    with urlopen(req, timeout=15) as response:
        return json.load(response)


if __name__ == "__main__":
    event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text())
    review = select(event, lookup, os.environ["GITHUB_RUN_ID"], os.environ["GITHUB_RUN_ATTEMPT"])
    if review:
        with open(os.environ["GITHUB_OUTPUT"], "a") as output:
            for key, value in dict(**vars(review), artifact=review.artifact).items():
                print(f"{key}={value}", file=output)
        if os.environ.get("SUMMARIZE"):
            origin = os.environ.get("REVIEW_ORIGIN", "").rstrip("/")
            with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as summary:
                print(f"### PR #{review.pr} · {review.target} · {review.mode} · `{review.sha}`", file=summary)
                if re.fullmatch(r"https://[a-zA-Z0-9.-]+", origin):
                    print(f"[Open the 3D review]({origin}{review.path})", file=summary)
                else:
                    print(f"Local review path `{review.path}` · [Host setup](https://github.com/{REPO}/blob/main/engineering-preview/README.md)", file=summary)
                print("Export and GLB checks passed. Engineering review pending. No clearance approval.", file=summary)
                print("Available after this run passes, for up to three days or until the PR changes or closes.", file=summary)
    elif os.environ.get("SUMMARIZE"):
        raise SystemExit("Review no longer requested")
