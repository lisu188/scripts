import os
import sys
import argparse
import subprocess
import json
import logging

def get_user_prs(owner, repo, user, headers=None):
    """Retrieve all pull requests created by the user using the GitHub Search API via gh api."""
    pr_numbers = []
    page = 1
    per_page = 100
    logging.info("Fetching PRs for user '%s' in repository '%s/%s'", user, owner, repo)
    while True:
        cmd = [
            "gh", "api", "search/issues",
            "-f", f"q=repo:{owner}/{repo}+type:pr+author:{user}",
            "-f", f"page={page}",
            "-f", f"per_page={per_page}"
        ]
        logging.debug("Running command: %s", " ".join(cmd))
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            logging.error("Error fetching PRs for '%s': %s", user, result.stderr)
            break

        try:
            data = json.loads(result.stdout)
        except json.JSONDecodeError as e:
            logging.error("Error parsing JSON for user '%s': %s", user, e)
            break

        items = data.get("items", [])
        logging.debug("Fetched %d items on page %d", len(items), page)
        if not items:
            logging.info("No items returned on page %d; ending pagination for user '%s'", page, user)
            break

        for item in items:
            pr_number = item.get("number")
            if pr_number:
                pr_numbers.append(pr_number)
                logging.debug("Found PR #%s", pr_number)

        if len(items) < per_page:
            logging.info("Reached last page of results for user '%s'", user)
            break
        page += 1

    logging.info("Total PRs found for user '%s': %d", user, len(pr_numbers))
    return pr_numbers

def get_pr_comment_count(owner, repo, pr_number, headers=None):
    """Fetch pull request details via gh api and sum its issue and review comment counts."""
    cmd = ["gh", "api", f"repos/{owner}/{repo}/pulls/{pr_number}"]
    logging.debug("Running command: %s", " ".join(cmd))
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        logging.error("Error fetching PR #%s: %s", pr_number, result.stderr)
        return 0
    try:
        pr_data = json.loads(result.stdout)
    except json.JSONDecodeError as e:
        logging.error("Error parsing JSON for PR #%s: %s", pr_number, e)
        return 0

    issue_comments = pr_data.get("comments", 0)
    review_comments = pr_data.get("review_comments", 0)
    logging.debug("PR #%s - Issue comments: %d, Review comments: %d", pr_number, issue_comments, review_comments)
    return issue_comments + review_comments

def process_user(owner, repo, user, headers=None):
    logging.info("Processing user: %s", user)
    pr_numbers = get_user_prs(owner, repo, user, headers)
    if not pr_numbers:
        logging.info("User '%s' has no PRs in '%s/%s'", user, owner, repo)
        print(f"  {user} has no PRs in {owner}/{repo}.")
        return

    total_comments = 0
    for pr_number in pr_numbers:
        comment_count = get_pr_comment_count(owner, repo, pr_number, headers)
        logging.debug("User '%s', PR #%s: %d comment(s)", user, pr_number, comment_count)
        total_comments += comment_count

    avg_comments = total_comments / len(pr_numbers)
    logging.info("User '%s' created %d PR(s) with an average of %.2f comment(s) per PR.",
                 user, len(pr_numbers), avg_comments)
    print(f"  {user} created {len(pr_numbers)} PR(s) with an average of {avg_comments:.2f} comment(s) per PR.")

def main():
    parser = argparse.ArgumentParser(
        description="Calculate average comment count for PRs created by specified users."
    )
    parser.add_argument(
        "repository",
        help="Repository in the format owner/repo (e.g., octocat/Hello-World)"
    )
    parser.add_argument(
        "users", nargs="+",
        help="List of GitHub usernames to process"
    )
    parser.add_argument(
        "--verbose", action="store_true", help="Enable verbose logging"
    )
    args = parser.parse_args()

    log_level = logging.DEBUG if args.verbose else logging.INFO
    logging.basicConfig(level=log_level, format="%(asctime)s - %(levelname)s - %(message)s")

    if "/" not in args.repository:
        logging.error("Repository must be in the format owner/repo")
        print("Repository must be in the format owner/repo")
        sys.exit(1)
    owner, repo = args.repository.split("/", 1)

    for user in args.users:
        process_user(owner, repo, user)

if __name__ == "__main__":
    main()
