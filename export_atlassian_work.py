import calendar
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote

import requests


IDENTITY_KEYS = {
    "name",
    "key",
    "username",
    "userName",
    "slug",
    "displayName",
    "emailAddress",
    "email",
}
NESTED_ACTOR_KEYS = {
    "user",
    "author",
    "actor",
    "reviewer",
    "updateAuthor",
    "creator",
    "assignee",
    "comment",
    "fromUser",
    "toUser",
}
RETRY_STATUSES = {429, 500, 502, 503, 504}


def env_value(*names, default=None):
    for name in names:
        value = os.getenv(name)
        if value:
            return value
    return default


def env_bool(name, default):
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "y", "on"}


def required_env(*names):
    value = env_value(*names)
    if not value:
        raise SystemExit(f"Missing environment variable: {' or '.join(names)}")
    return value


def subtract_months(value, months):
    month_index = value.month - months - 1
    year = value.year + month_index // 12
    month = month_index % 12 + 1
    day = min(value.day, calendar.monthrange(year, month)[1])
    return value.replace(year=year, month=month, day=day)


def parse_time(value):
    if value is None or value == "":
        return None
    if isinstance(value, (int, float)):
        timestamp = float(value)
        if timestamp > 100_000_000_000:
            timestamp /= 1000
        try:
            return datetime.fromtimestamp(timestamp, timezone.utc)
        except (OverflowError, OSError, ValueError):
            return None
    text = str(value).strip()
    if text.isdigit():
        return parse_time(int(text))
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def in_window(value, since, until):
    parsed = parse_time(value)
    return parsed is not None and since <= parsed <= until


def normalized(value):
    if value is None:
        return ""
    return str(value).strip().casefold()


def identity_values(value):
    if not isinstance(value, dict):
        return set()
    found = set()
    for key in IDENTITY_KEYS:
        item = value.get(key)
        if isinstance(item, (str, int)) and normalized(item):
            found.add(normalized(item))
    for key in NESTED_ACTOR_KEYS:
        nested = value.get(key)
        if isinstance(nested, dict):
            found.update(identity_values(nested))
    return found


def matches_user(value, aliases):
    return bool(identity_values(value).intersection(aliases))


def text_matches_user(value, aliases):
    if isinstance(value, dict):
        return matches_user(value, aliases)
    return normalized(value) in aliases if value is not None else False


class RestClient:
    def __init__(self, base_url, token, verify_tls=True, timeout=60):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({
            "Authorization": f"Bearer {token}",
            "Accept": "application/json",
        })
        self.session.verify = verify_tls

    def get(self, path, params=None):
        url = f"{self.base_url}{path}"
        last_error = None
        for attempt in range(6):
            response = self.session.get(url, params=params, timeout=self.timeout)
            if response.status_code in RETRY_STATUSES and attempt < 5:
                retry_after = response.headers.get("Retry-After")
                try:
                    delay = float(retry_after) if retry_after else 2 ** attempt
                except ValueError:
                    delay = 2 ** attempt
                time.sleep(min(delay, 60))
                continue
            try:
                response.raise_for_status()
            except requests.HTTPError as exc:
                last_error = exc
                raise
            if not response.content:
                return {}
            return response.json()
        raise RuntimeError(f"Request failed after retries: {url}") from last_error


def jira_search(client, jql):
    issues = []
    start_at = 0
    while True:
        data = client.get(
            "/rest/api/2/search",
            params={
                "jql": jql,
                "startAt": start_at,
                "maxResults": 100,
                "fields": "updated",
            },
        )
        page = data.get("issues", [])
        issues.extend(page)
        if not page:
            break
        start_at += len(page)
        total = data.get("total")
        if total is not None and start_at >= int(total):
            break
    return issues


def jira_paginated(client, path, result_key, warnings, label):
    result = []
    start_at = 0
    while True:
        try:
            data = client.get(path, params={"startAt": start_at, "maxResults": 100})
        except Exception as exc:
            warnings.append(f"{label}: {exc}")
            return result
        page = data.get(result_key, [])
        result.extend(page)
        if not page:
            break
        start_at += len(page)
        total = data.get("total")
        if total is not None and start_at >= int(total):
            break
        if total is None and len(page) < 100:
            break
    return result


def safe_jira_get(client, path, params, warnings, label):
    try:
        return client.get(path, params=params)
    except Exception as exc:
        warnings.append(f"{label}: {exc}")
        return None


def collect_jira_work(client, jira_base, aliases, since, until, jql, warnings):
    candidate_map = {item.get("key"): item for item in jira_search(client, jql) if item.get("key")}
    if not env_value("JIRA_JQL"):
        worklog_jql = f'worklogDate >= "{since.strftime("%Y-%m-%d")}"'
        try:
            for item in jira_search(client, worklog_jql):
                if item.get("key"):
                    candidate_map.setdefault(item["key"], item)
        except Exception as exc:
            warnings.append(f"Jira worklog-date search unavailable; worklogs on issues not otherwise updated may be missed: {exc}")
    candidates = list(candidate_map.values())
    print(f"Jira: {len(candidates)} candidate issues in the selected period")
    exported = []
    for index, candidate in enumerate(candidates, 1):
        key = candidate.get("key")
        if not key:
            continue
        encoded_key = quote(key, safe="")
        detail = safe_jira_get(
            client,
            f"/rest/api/2/issue/{encoded_key}",
            {"fields": "*all", "expand": "changelog"},
            warnings,
            f"Jira issue {key}",
        )
        if not detail:
            continue
        fields = detail.get("fields", {})
        comments = jira_paginated(
            client,
            f"/rest/api/2/issue/{encoded_key}/comment",
            "comments",
            warnings,
            f"Jira comments {key}",
        )
        worklogs = jira_paginated(
            client,
            f"/rest/api/2/issue/{encoded_key}/worklog",
            "worklogs",
            warnings,
            f"Jira worklogs {key}",
        )
        histories = detail.get("changelog", {}).get("histories", [])
        recent_comments = [
            {**item, "is_mine": matches_user(item.get("author"), aliases) or matches_user(item.get("updateAuthor"), aliases)}
            for item in comments
            if in_window(item.get("created"), since, until) or in_window(item.get("updated"), since, until)
        ]
        recent_worklogs = [
            {**item, "is_mine": matches_user(item.get("author"), aliases) or matches_user(item.get("updateAuthor"), aliases)}
            for item in worklogs
            if in_window(item.get("started"), since, until) or in_window(item.get("updated"), since, until)
        ]
        recent_histories = [
            {**item, "is_mine": matches_user(item.get("author"), aliases)}
            for item in histories
            if in_window(item.get("created"), since, until)
        ]
        direct_relation = any(
            matches_user(fields.get(field), aliases)
            for field in ("assignee", "reporter", "creator")
        )
        assigned_to_me = any(
            str(change.get("field", "")).casefold() == "assignee"
            and (
                text_matches_user(change.get("to"), aliases)
                or text_matches_user(change.get("toString"), aliases)
            )
            for history in recent_histories
            for change in history.get("items", [])
        )
        my_activity = (
            any(item.get("is_mine") for item in recent_comments)
            or any(item.get("is_mine") for item in recent_worklogs)
            or any(item.get("is_mine") for item in recent_histories)
        )
        if not (direct_relation or assigned_to_me or my_activity):
            continue
        detail["url"] = f"{jira_base.rstrip('/')}/browse/{key}"
        detail["recent_comments"] = recent_comments
        detail["recent_worklogs"] = recent_worklogs
        detail["recent_changelog"] = recent_histories
        detail["my_activity"] = {
            "direct_relation": direct_relation,
            "assigned_to_me_during_period": assigned_to_me,
            "comments": sum(item["is_mine"] for item in recent_comments),
            "worklogs": sum(item["is_mine"] for item in recent_worklogs),
            "changes": sum(item["is_mine"] for item in recent_histories),
        }
        exported.append(detail)
        if index % 25 == 0:
            print(f"Jira: inspected {index}/{len(candidates)} issues")
    return exported


def bitbucket_pages(client, path, params=None):
    start = 0
    while True:
        query = dict(params or {})
        query.update({"start": start, "limit": 100})
        data = client.get(path, params=query)
        values = data.get("values", [])
        for value in values:
            yield value
        if data.get("isLastPage", len(values) < 100):
            break
        next_start = data.get("nextPageStart")
        if next_start is None or int(next_start) == start:
            break
        start = int(next_start)


def safe_bitbucket_pages(client, path, params, warnings, label):
    try:
        return list(bitbucket_pages(client, path, params))
    except Exception as exc:
        warnings.append(f"Bitbucket {label}: {exc}")
        return []


def add_commit(commit_index, project_key, project_name, repo_slug, repo_name, commit, aliases, since, until, branch=None, pr_id=None):
    author = commit.get("author") or {}
    recent = in_window(commit.get("authorTimestamp"), since, until) or in_window(commit.get("committerTimestamp"), since, until)
    if not recent or not matches_user(author, aliases):
        return
    commit_id = commit.get("id")
    if not commit_id:
        return
    index_key = (project_key, repo_slug, commit_id)
    if index_key not in commit_index:
        record = dict(commit)
        record.update({
            "project_key": project_key,
            "project_name": project_name,
            "repository_slug": repo_slug,
            "repository_name": repo_name,
            "branches": [],
            "pull_requests": [],
            "changes": [],
        })
        commit_index[index_key] = record
    record = commit_index[index_key]
    if branch and branch not in record["branches"]:
        record["branches"].append(branch)
    if pr_id is not None and pr_id not in record["pull_requests"]:
        record["pull_requests"].append(pr_id)


def collect_bitbucket_work(client, bb_base, aliases, since, until, warnings):
    projects = safe_bitbucket_pages(
        client,
        "/rest/api/1.0/projects",
        {},
        warnings,
        "projects",
    )
    repositories = []
    pull_requests = []
    commit_index = {}
    scan_all_branches = env_bool("BB_SCAN_ALL_BRANCHES", True)
    include_commit_changes = env_bool("BB_INCLUDE_COMMIT_CHANGES", True)
    print(f"Bitbucket: {len(projects)} visible projects")

    for project in projects:
        project_key = project.get("key")
        if not project_key:
            continue
        encoded_project = quote(project_key, safe="")
        repos = safe_bitbucket_pages(
            client,
            f"/rest/api/1.0/projects/{encoded_project}/repos",
            {},
            warnings,
            f"repositories in {project_key}",
        )
        for repo in repos:
            repo_slug = repo.get("slug")
            if not repo_slug:
                continue
            encoded_repo = quote(repo_slug, safe="")
            repo_path = f"/rest/api/1.0/projects/{encoded_project}/repos/{encoded_repo}"
            project_name = project.get("name", project_key)
            repo_name = repo.get("name", repo_slug)
            repositories.append({
                "project_key": project_key,
                "project_name": project_name,
                "slug": repo_slug,
                "name": repo_name,
                "url": f"{bb_base.rstrip('/')}/projects/{encoded_project}/repos/{encoded_repo}/browse",
            })

            prs = safe_bitbucket_pages(
                client,
                f"{repo_path}/pull-requests",
                {"state": "ALL"},
                warnings,
                f"pull requests in {project_key}/{repo_slug}",
            )
            for pr in prs:
                if not (
                    in_window(pr.get("createdDate"), since, until)
                    or in_window(pr.get("updatedDate"), since, until)
                ):
                    continue
                pr_id = pr.get("id")
                if pr_id is None:
                    continue
                activities = safe_bitbucket_pages(
                    client,
                    f"{repo_path}/pull-requests/{pr_id}/activities",
                    {},
                    warnings,
                    f"PR activities {project_key}/{repo_slug}#{pr_id}",
                )
                comments = safe_bitbucket_pages(
                    client,
                    f"{repo_path}/pull-requests/{pr_id}/comments",
                    {},
                    warnings,
                    f"PR comments {project_key}/{repo_slug}#{pr_id}",
                )
                pr_commits = safe_bitbucket_pages(
                    client,
                    f"{repo_path}/pull-requests/{pr_id}/commits",
                    {},
                    warnings,
                    f"PR commits {project_key}/{repo_slug}#{pr_id}",
                )
                recent_activities = [
                    {**item, "is_mine": matches_user(item, aliases)}
                    for item in activities
                    if in_window(item.get("createdDate"), since, until)
                ]
                recent_comments = [
                    {**item, "is_mine": matches_user(item.get("author"), aliases) or matches_user(item.get("updateAuthor"), aliases)}
                    for item in comments
                    if in_window(item.get("createdDate"), since, until) or in_window(item.get("updatedDate"), since, until)
                ]
                recent_my_activity = any(item.get("is_mine") for item in recent_activities)
                recent_my_comment = any(item.get("is_mine") for item in recent_comments)
                recent_my_commit = any(
                    (in_window(item.get("authorTimestamp"), since, until) or in_window(item.get("committerTimestamp"), since, until))
                    and matches_user(item.get("author"), aliases)
                    for item in pr_commits
                )
                author_is_me = matches_user(pr.get("author"), aliases)
                my_participants = [
                    item for item in pr.get("participants", [])
                    if matches_user(item.get("user"), aliases)
                ]
                participant_is_relevant = bool(my_participants) and in_window(pr.get("updatedDate"), since, until)
                if not (author_is_me or recent_my_activity or recent_my_comment or recent_my_commit or participant_is_relevant):
                    continue
                pr_record = dict(pr)
                pr_record.update({
                    "project_key": project_key,
                    "project_name": project_name,
                    "repository_slug": repo_slug,
                    "repository_name": repo_name,
                    "url": f"{bb_base.rstrip('/')}/projects/{encoded_project}/repos/{encoded_repo}/pull-requests/{pr_id}",
                    "authored_by_me": author_is_me,
                    "my_participants": my_participants,
                    "recent_activities": recent_activities,
                    "recent_comments": recent_comments,
                    "commits": [
                        {**item, "is_mine": matches_user(item.get("author"), aliases)}
                        for item in pr_commits
                    ],
                })
                pull_requests.append(pr_record)
                source_branch = (pr.get("fromRef") or {}).get("id")
                for commit in pr_commits:
                    add_commit(
                        commit_index,
                        project_key,
                        project_name,
                        repo_slug,
                        repo_name,
                        commit,
                        aliases,
                        since,
                        until,
                        branch=source_branch,
                        pr_id=pr_id,
                    )

            branches = safe_bitbucket_pages(
                client,
                f"{repo_path}/branches",
                {},
                warnings,
                f"branches in {project_key}/{repo_slug}",
            )
            default_branch = repo.get("defaultBranch") or {}
            if not scan_all_branches:
                branches = [default_branch] if default_branch.get("id") else []
            if not branches and default_branch.get("id"):
                branches = [default_branch]
            if not branches:
                branches = [None]
            for branch in branches:
                branch_ref = (branch or {}).get("id")
                params = {"until": branch_ref} if branch_ref else {}
                commits = safe_bitbucket_pages(
                    client,
                    f"{repo_path}/commits",
                    params,
                    warnings,
                    f"commits in {project_key}/{repo_slug} ({branch_ref or 'default branch'})",
                )
                for commit in commits:
                    add_commit(
                        commit_index,
                        project_key,
                        project_name,
                        repo_slug,
                        repo_name,
                        commit,
                        aliases,
                        since,
                        until,
                        branch=branch_ref,
                    )

    for record in commit_index.values():
        project_key = quote(record["project_key"], safe="")
        repo_slug = quote(record["repository_slug"], safe="")
        commit_id = quote(record["id"], safe="")
        commit_path = f"/rest/api/1.0/projects/{project_key}/repos/{repo_slug}/commits/{commit_id}"
        if include_commit_changes:
            record["changes"] = safe_bitbucket_pages(
                client,
                f"{commit_path}/changes",
                {},
                warnings,
                f"commit changes {record['repository_slug']}@{record['id'][:8]}",
            )
        record["recent_comments"] = [
            {**item, "is_mine": matches_user(item.get("author"), aliases)}
            for item in safe_bitbucket_pages(
                client,
                f"{commit_path}/comments",
                {},
                warnings,
                f"commit comments {record['repository_slug']}@{record['id'][:8]}",
            )
            if in_window(item.get("createdDate") or item.get("updatedDate"), since, until)
        ]

    commits = list(commit_index.values())
    for commit in commits:
        commit["branches"].sort()
        commit["pull_requests"].sort()
        commit["url"] = (
            f"{bb_base.rstrip('/')}/projects/{quote(commit['project_key'], safe='')}"
            f"/repos/{quote(commit['repository_slug'], safe='')}/commits/{quote(commit['id'], safe='')}"
        )
    commits.sort(key=lambda item: parse_time(item.get("authorTimestamp") or item.get("committerTimestamp")) or since, reverse=True)
    return repositories, pull_requests, commits


def render_text(value):
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    if isinstance(value, (int, float, bool)):
        return str(value)
    if isinstance(value, list):
        return "\n".join(part for part in (render_text(item) for item in value) if part)
    if isinstance(value, dict):
        if isinstance(value.get("text"), str):
            return value["text"]
        if "content" in value:
            return "\n".join(part for part in (render_text(item) for item in value.get("content", [])) if part)
        if "value" in value:
            return render_text(value["value"])
        return json.dumps(value, ensure_ascii=False, default=str)
    return str(value)


def actor_label(actor):
    if not isinstance(actor, dict):
        return "Unknown"
    return (
        actor.get("displayName")
        or actor.get("name")
        or actor.get("slug")
        or actor.get("emailAddress")
        or actor.get("email")
        or "Unknown"
    )


def display_time(value):
    parsed = parse_time(value)
    return parsed.isoformat(timespec="seconds") if parsed else str(value or "")


def markdown_report(payload):
    lines = [
        "# Engineering work export",
        "",
        f"Period: {payload['metadata']['since']} to {payload['metadata']['until']}",
        "",
        f"- Jira issues: {len(payload['jira']['issues'])}",
        f"- Bitbucket pull requests: {len(payload['bitbucket']['pull_requests'])}",
        f"- Bitbucket commits: {len(payload['bitbucket']['commits'])}",
        "",
    ]
    lines.extend(["# Jira", ""])
    for issue in payload["jira"]["issues"]:
        fields = issue.get("fields", {})
        project = fields.get("project") or {}
        status = fields.get("status") or {}
        issue_type = fields.get("issuetype") or {}
        lines.extend([
            f"## {issue.get('key', '')}: {render_text(fields.get('summary'))}",
            "",
            f"- URL: {issue.get('url', '')}",
            f"- Project: {project.get('name', '')}",
            f"- Type: {issue_type.get('name', '')}",
            f"- Status: {status.get('name', '')}",
            f"- Created: {fields.get('created', '')}",
            f"- Updated: {fields.get('updated', '')}",
            "",
        ])
        description = render_text(fields.get("description"))
        if description:
            lines.extend(["### Description", "", description, ""])
        environment = render_text(fields.get("environment"))
        if environment:
            lines.extend(["### Environment", "", environment, ""])
        custom_fields = {
            key: value for key, value in fields.items()
            if key.startswith("customfield_") and value not in (None, "", [], {})
        }
        if custom_fields:
            lines.extend(["### Custom fields", "", "```json", json.dumps(custom_fields, ensure_ascii=False, indent=2, default=str), "```", ""])
        if issue.get("recent_comments"):
            lines.extend(["### Recent comments", ""])
            for comment in issue["recent_comments"]:
                lines.extend([
                    f"#### {display_time(comment.get('created'))} — {actor_label(comment.get('author'))}{' (me)' if comment.get('is_mine') else ''}",
                    "",
                    render_text(comment.get("body")),
                    "",
                ])
        if issue.get("recent_worklogs"):
            lines.extend(["### Recent worklogs", ""])
            for worklog in issue["recent_worklogs"]:
                lines.extend([
                    f"- {display_time(worklog.get('started'))} — {actor_label(worklog.get('author'))}{' (me)' if worklog.get('is_mine') else ''} — {worklog.get('timeSpent', '')}",
                    f"  {render_text(worklog.get('comment'))}" if worklog.get("comment") else "",
                ])
            lines.append("")
        if issue.get("recent_changelog"):
            lines.extend(["### Recent changes", ""])
            for history in issue["recent_changelog"]:
                lines.append(f"- {display_time(history.get('created'))} — {actor_label(history.get('author'))}{' (me)' if history.get('is_mine') else ''}")
                for change in history.get("items", []):
                    field = change.get("field") or change.get("fieldtype") or "field"
                    old = change.get("fromString") or change.get("from") or ""
                    new = change.get("toString") or change.get("to") or ""
                    lines.append(f"  - {field}: {old} → {new}")
            lines.append("")

    lines.extend(["# Bitbucket pull requests", ""])
    for pr in payload["bitbucket"]["pull_requests"]:
        project_repo = f"{pr.get('project_key', '')}/{pr.get('repository_slug', '')}"
        lines.extend([
            f"## {project_repo} PR #{pr.get('id')}: {pr.get('title', '')}",
            "",
            f"- URL: {pr.get('url', '')}",
            f"- State: {pr.get('state', '')}",
            f"- Author: {actor_label(pr.get('author'))}",
            f"- Created: {display_time(pr.get('createdDate'))}",
            f"- Updated: {display_time(pr.get('updatedDate'))}",
            f"- Source: {(pr.get('fromRef') or {}).get('displayId', '')}",
            f"- Target: {(pr.get('toRef') or {}).get('displayId', '')}",
            "",
        ])
        description = render_text(pr.get("description"))
        if description:
            lines.extend(["### Description", "", description, ""])
        if pr.get("recent_comments"):
            lines.extend(["### Recent comments", ""])
            for comment in pr["recent_comments"]:
                lines.extend([
                    f"#### {display_time(comment.get('createdDate') or comment.get('updatedDate'))} — {actor_label(comment.get('author'))}{' (me)' if comment.get('is_mine') else ''}",
                    "",
                    render_text(comment.get("text") or comment.get("body")),
                    "",
                ])
        if pr.get("recent_activities"):
            lines.extend(["### Review and PR activity", ""])
            for activity in pr["recent_activities"]:
                actor = activity.get("user") or activity.get("author") or activity.get("reviewer")
                action = activity.get("action") or activity.get("commentAction") or activity.get("eventType") or "activity"
                comment = activity.get("comment") or {}
                detail = comment.get("text") or comment.get("body") or (activity.get("commit") or {}).get("message") or ""
                lines.append(f"- {display_time(activity.get('createdDate'))} — {actor_label(actor)} — {action}{' (me)' if activity.get('is_mine') else ''}")
                if detail:
                    lines.append(f"  {render_text(detail)}")
            lines.append("")
        if pr.get("commits"):
            lines.extend(["### Pull request commits", ""])
            for commit in pr["commits"]:
                lines.append(f"- {commit.get('displayId') or commit.get('id', '')[:8]} — {actor_label(commit.get('author'))} — {render_text(commit.get('message'))}")
            lines.append("")

    lines.extend(["# Bitbucket commits", ""])
    for commit in payload["bitbucket"]["commits"]:
        lines.extend([
            f"## {commit.get('project_key', '')}/{commit.get('repository_slug', '')} — {commit.get('displayId') or commit.get('id', '')[:8]}",
            "",
            f"- URL: {commit.get('url', '')}",
            f"- Date: {display_time(commit.get('authorTimestamp') or commit.get('committerTimestamp'))}",
            f"- Author: {actor_label(commit.get('author'))}",
            f"- Branches: {', '.join(commit.get('branches', []))}",
            f"- Pull requests: {', '.join(str(item) for item in commit.get('pull_requests', []))}",
            "",
            render_text(commit.get("message")),
            "",
        ])
        if commit.get("changes"):
            lines.extend(["### Changed files", ""])
            for change in commit["changes"]:
                path = change.get("path") or {}
                path_text = path.get("toString") or path.get("name") or render_text(path)
                lines.append(f"- {change.get('type', '')} {path_text}".strip())
            lines.append("")
        if commit.get("recent_comments"):
            lines.extend(["### Commit comments", ""])
            for comment in commit["recent_comments"]:
                lines.append(f"- {display_time(comment.get('createdDate') or comment.get('updatedDate'))} — {actor_label(comment.get('author'))}{' (me)' if comment.get('is_mine') else ''}: {render_text(comment.get('text') or comment.get('body'))}")
            lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def main():
    jira_url = required_env("JIRA_URL", "JIRA_SERVER_URL")
    bitbucket_url = required_env("BITBUCKET_URL", "BB_SERVER_URL", "BB_URL")
    jira_token = required_env("JIRA_TOKEN")
    bitbucket_token = required_env("BITBUCKET_TOKEN", "BB_TOKEN")
    verify_tls = env_bool("ATLASSIAN_VERIFY_TLS", True)
    timeout = int(env_value("HTTP_TIMEOUT", default="60"))
    now = datetime.now(timezone.utc)
    since = subtract_months(now, 3)
    warnings = []

    jira = RestClient(jira_url, jira_token, verify_tls, timeout)
    bitbucket = RestClient(bitbucket_url, bitbucket_token, verify_tls, timeout)

    myself = jira.get("/rest/api/2/myself")
    aliases = identity_values(myself)
    for name, value in (
        ("BB_USERNAME", env_value("BB_USERNAME", "BB_USER")),
        ("BB_EMAIL", env_value("BB_EMAIL")),
        ("BB_DISPLAY_NAME", env_value("BB_DISPLAY_NAME")),
    ):
        if value:
            aliases.add(normalized(value))
    if not aliases:
        raise SystemExit("Could not identify the Jira user returned by /rest/api/2/myself")

    since_date = since.strftime("%Y-%m-%d")
    jql = env_value("JIRA_JQL") or f'updated >= "{since_date}" ORDER BY updated ASC'
    print(f"Export window: {since.isoformat()} -> {now.isoformat()}")
    print(f"Jira identity: {myself.get('displayName') or myself.get('name') or 'authenticated user'}")
    if not any("@" in alias for alias in aliases) and not env_value("BB_USERNAME", "BB_USER"):
        warnings.append("Bitbucket identity matching may be incomplete. Set BB_USERNAME and/or BB_EMAIL if your Bitbucket identity differs from Jira or your email is hidden.")

    jira_issues = collect_jira_work(jira, jira_url, aliases, since, now, jql, warnings)
    repositories, pull_requests, commits = collect_bitbucket_work(
        bitbucket,
        bitbucket_url,
        aliases,
        since,
        now,
        warnings,
    )

    payload = {
        "metadata": {
            "generated_at": now.isoformat(),
            "since": since.isoformat(),
            "until": now.isoformat(),
            "jira_url": jira_url.rstrip("/"),
            "bitbucket_url": bitbucket_url.rstrip("/"),
            "jira_user": {
                "name": myself.get("name"),
                "key": myself.get("key"),
                "displayName": myself.get("displayName"),
                "emailAddress": myself.get("emailAddress"),
            },
            "jira_jql": jql,
            "bitbucket_identity_overrides": {
                "username": env_value("BB_USERNAME", "BB_USER"),
                "email": env_value("BB_EMAIL"),
                "display_name": env_value("BB_DISPLAY_NAME"),
            },
        },
        "jira": {"issues": jira_issues},
        "bitbucket": {
            "repositories_scanned": repositories,
            "pull_requests": pull_requests,
            "commits": commits,
        },
        "warnings": warnings,
    }

    output_dir = Path(env_value("OUTPUT_DIR", default="work-export"))
    output_dir.mkdir(parents=True, exist_ok=True)
    date_stamp = now.strftime("%Y%m%d")
    json_path = output_dir / f"work_export_{date_stamp}.json"
    markdown_path = output_dir / f"work_export_{date_stamp}.md"
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    markdown_path.write_text(markdown_report(payload), encoding="utf-8")

    print(f"Jira issues exported: {len(jira_issues)}")
    print(f"Bitbucket repositories scanned: {len(repositories)}")
    print(f"Bitbucket pull requests exported: {len(pull_requests)}")
    print(f"Bitbucket commits exported: {len(commits)}")
    print(f"JSON: {json_path.resolve()}")
    print(f"Markdown: {markdown_path.resolve()}")
    if warnings:
        print(f"Warnings: {len(warnings)}; see the warnings array in the JSON export")


if __name__ == "__main__":
    main()