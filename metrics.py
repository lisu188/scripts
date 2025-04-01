import os
import sys
import argparse
import requests
import logging

def get_github_headers():
    token = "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"
    headers = {
        "Accept": "application/vnd.github+json"
    }
    if token:
        headers["Authorization"] = f"token {token}"
    logging.debug("Using headers: %s", headers)
    return headers

def get_user_prs(owner, repo, user, headers):
    """Retrieve all pull requests created by the user using the GitHub Search API."""
    pr_numbers = []
    page = 1
    per_page = 100
    logging.info("Fetching PRs for user '%s' in repository '%s/%s'", user, owner, repo)
    while True:
        search_url = (
            f"https://api.github.com/search/issues?q=repo:{owner}/{repo}+type:pr+author:{user}"
            f"&page={page}&per_page={per_page}"
        )
        logging.debug("Requesting URL: %s", search_url)
        response = requests.get(search_url, headers=headers)
        logging.debug("Response status code: %s", response.status_code)
        if response.status_code != 200:
            logging.error("Error fetching PRs for '%s': %s %s", user, response.status_code, response.text)
            break

        data = response.json()
        items = data.get("items", [])
        logging.debug("Fetched %d items on page %d", len(items), page)
        if not items:
            logging.info("No items returned on page %d; ending pagination for user '%s'", page, user)
            break

        # Extract PR numbers from search results
        for item in items:
            pr_number = item.get("number")
            if pr_number:
                pr_numbers.append(pr_number)
                logging.debug("Found PR #%s", pr_number)

        # If fewer than per_page results were returned, we have reached the last page
        if len(items) < per_page:
            logging.info("Reached last page of results for user '%s'", user)
            break
        page += 1

    logging.info("Total PRs found for user '%s': %d", user, len(pr_numbers))
    return pr_numbers

def get_pr_comment_count(owner, repo, pr_number, headers):
    """Fetch pull request details and sum its issue and review comment counts."""
    pr_url = f"https://api.github.com/repos/{owner}/{repo}/pulls/{pr_number}"
    logging.debug("Fetching details for PR #%d from URL: %s", pr_number, pr_url)
    response = requests.get(pr_url, headers=headers)
    logging.debug("Response status for PR #%d: %s", pr_number, response.status_code)
    if response.status_code != 200:
        logging.error("Error fetching PR #%s: %s %s", pr_number, response.status_code, response.text)
        return 0
    pr_data = response.json()
    # 'comments' holds the issue comments and 'review_comments' the review comments.
    issue_comments = pr_data.get("comments", 0)
    review_comments = pr_data.get("review_comments", 0)
    logging.debug("PR #%d - Issue comments: %d, Review comments: %d", pr_number, issue_comments, review_comments)
    return issue_comments + review_comments

def process_user(owner, repo, user, headers):
    logging.info("Processing user: %s", user)
    pr_numbers = get_user_prs(owner, repo, user, headers)
    if not pr_numbers:
        logging.info("User '%s' has no PRs in '%s/%s'", user, owner, repo)
        print(f"  {user} has no PRs in {owner}/{repo}.")
        return

    total_comments = 0
    for pr_number in pr_numbers:
        comment_count = get_pr_comment_count(owner, repo, pr_number, headers)
        logging.debug("User '%s', PR #%d: %d comment(s)", user, pr_number, comment_count)
        total_comments += comment_count

    avg_comments = total_comments / len(pr_numbers)
    logging.info("User '%s' created %d PR(s) with an average of %.2f comment(s) per PR.", user, len(pr_numbers), avg_comments)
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

    # Set up logging configuration
    log_level = logging.DEBUG if args.verbose else logging.INFO
    logging.basicConfig(level=log_level, format="%(asctime)s - %(levelname)s - %(message)s")

    if "/" not in args.repository:
        logging.error("Repository must be in the format owner/repo")
        print("Repository must be in the format owner/repo")
        sys.exit(1)
    owner, repo = args.repository.split("/", 1)

    headers = get_github_headers()

    for user in args.users:
        process_user(owner, repo, user, headers)

if __name__ == "__main__":
    main()
