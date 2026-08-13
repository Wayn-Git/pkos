GitHub Tools Reference

This document describes all 20 available GitHub tools, including what each tool does, when to use it, its important parameters, expected output, and how it should be used efficiently.

The tools fall into four areas:

Repository and account discovery
Issues and issue search
Commits and pull requests
GitHub Actions
1. Repositories & Access
list_repositories
Purpose

Lists repositories accessible to the authenticated GitHub account.

This is the general-purpose repository discovery tool. Use it when you need to determine which repositories the connected GitHub account can access.

Parameters
Parameter	Type	Required	Description
page_size	integer	No	Maximum number of repositories to return. Default: 20.
page_offset	integer	No	Zero-based pagination offset. Default: 0.
owner	string	No	Restricts results to repositories owned by a specific GitHub user or organization.
include_search_index_status	boolean	No	Includes metadata indicating whether repository code-search indexing is available.
Example use
list_repositories()

Or:

list_repositories(
    page_size=50,
    owner="my-org",
    include_search_index_status=true
)
Use this when

You need to:

Discover available repositories.
Find the repository containing a project.
Determine whether a connected account has access to a repository.
Get repository metadata before performing repository-specific operations.
Efficiency

Use owner when you already know the owner. If you only need to discover repositories, start with a relatively small page_size and paginate only when necessary.

list_repositories_by_affiliation
Purpose

Lists repositories accessible to the authenticated user based on GitHub affiliation.

Affiliation describes how the user is related to the repository, such as being the owner, collaborator, or organization member.

Parameters
Parameter	Type	Required	Description
affiliation	string	Yes	GitHub affiliation filter. Examples include owner, collaborator, and organization_member.
page_size	integer	No	Maximum number of results. Default: 100.
page_offset	integer	No	Zero-based pagination offset. Default: 0.
Example
list_repositories_by_affiliation(
    affiliation="owner"
)
Use this when

You specifically care about the user's relationship to repositories.

For example:

Find repositories the user owns.
Find repositories where the user is a collaborator.
Find repositories available through organization membership.
Efficiency

Prefer this over list_repositories when the affiliation is already known. It reduces unnecessary repository results.

list_repositories_by_installation
Purpose

Lists repositories accessible through a specific GitHub App installation.

A GitHub App can be installed on particular organizations or accounts and granted access to selected repositories.

Parameters
Parameter	Type	Required	Description
installation_id	integer	Yes	GitHub App installation ID.
page_size	integer	No	Maximum number of repositories. Default: 20.
page_offset	integer	No	Pagination offset. Default: 0.
Example
list_repositories_by_installation(
    installation_id=123456
)
Use this when

You first need to determine which repositories a particular GitHub App installation can access.

Typical workflow
list_installations
        ↓
obtain installation_id
        ↓
list_repositories_by_installation
        ↓
inspect available repositories
list_installations
Purpose

Lists all organizations where the authenticated user has installed the GitHub App.

Parameters

None.

Example
list_installations()
Use this when

You need to understand which GitHub organizations are connected to the GitHub App.

This is especially useful before using:

list_repositories_by_installation
Efficiency

Use this as the first step when you need to investigate GitHub App installations. Do not call it repeatedly if you already know the installation ID.

list_installed_accounts
Purpose

Lists all accounts where the user has installed the GitHub App.

This is broader than organization-only installation discovery.

Parameters

None.

Example
list_installed_accounts()
Use this when

You need to determine which GitHub accounts are connected to the application.

This can include accounts beyond organizations depending on the GitHub connection.

Difference from list_installations

list_installations focuses on GitHub App installations associated with organizations.

list_installed_accounts provides the accounts where the application has been installed.

list_user_orgs
Purpose

Lists organizations that the authenticated GitHub user belongs to.

Parameters

None.

Example
list_user_orgs()
Use this when

You need to determine:

Which organizations the user belongs to.
Whether a repository might belong to an organization.
Which organization context should be investigated next.
Important distinction

This describes the user's GitHub organization memberships. It does not necessarily mean the GitHub App has access to every repository within those organizations.

list_user_org_memberships
Purpose

Lists the authenticated user's organization memberships.

This provides membership information rather than simply returning organization names.

Parameters

None.

Example
list_user_org_memberships()
Use this when

You need more detailed organization membership information.

For example, it can be useful when determining the user's relationship with an organization before investigating repositories.

Difference from list_user_orgs

Use:

list_user_orgs

for organization discovery.

Use:

list_user_org_memberships

when membership information itself matters.

2. Issues
list_recent_issues
Purpose

Returns the most recent GitHub issues accessible to the user.

The connector automatically handles pagination until it reaches the requested number of results or there are no more results.

Parameters
Parameter	Type	Required	Description
top_k	integer	No	Maximum number of issues to return. Default: 20.
Example
list_recent_issues(
    top_k=20
)
Use this when

You want a quick overview of recent issues without constructing a search query.

Useful for:

Reviewing recent project activity.
Finding recently created issues.
Getting a quick project-maintenance overview.
Efficiency

Use this instead of search_issues when you simply want recent issues and don't need filtering.

search_issues
Purpose

Searches GitHub issues using GitHub's issue-search syntax.

It can search one repository or all repositories accessible to the connected account.

Parameters
Parameter	Type	Required	Description
query	string	Yes	GitHub issue search query.
repository_full_name	string/list	No	Restricts search to one or more repositories.
repository_id	integer/list	No	Restricts search using repository IDs.
repository_url	string/list	No	Restricts search using repository URLs.
topn	integer	No	Maximum number of results. Default: 20.
sort	enum	No	best-match, created, updated, comments, reactions, or interactions.
order	enum	No	asc or desc.
state	enum	No	open or closed.
Example
search_issues(
    query="authentication",
    repository_full_name="owner/project",
    state="open"
)

GitHub qualifiers can also be included directly:

search_issues(
    query="repo:owner/project authentication"
)
Use this when

You need targeted issue discovery.

Examples:

"Find open authentication issues"
"Find issues mentioning PostgreSQL"
"Find recently updated bugs"
"Find issues in PKOS"
Efficiency

If you know the repository, restrict the search to it.

Prefer:

repo:owner/project bug

over searching every accessible repository when the project is already known.

3. Commits
search_commits
Purpose

Searches GitHub commits globally, by organization, or within specific repositories.

It can also be used to retrieve recent commits from a repository.

Parameters
Parameter	Type	Required	Description
query	string	Yes	Commit search text.
repository_full_name	string/list	No	Repository restriction.
repository_id	integer/list	No	Repository ID restriction.
repository_url	string/list	No	Repository URL restriction.
org	string	No	Organization restriction.
topn	integer	No	Maximum results. Default: 20.
sort	enum	No	best-match, author-date, or committer-date.
order	enum	No	asc or desc.
Searching commits

For text-based searches:

search_commits(
    query="authentication",
    repository_full_name="owner/project"
)
Listing recent commits

The tool supports an empty search query when a repository is specified:

search_commits(
    query="",
    repository_full_name="owner/project"
)

This retrieves recent commits in descending order.

Use this when

You need to:

Find commits related to a feature.
Search commit messages.
Investigate project history.
Find recent development activity.
Track when a particular change was introduced.
Efficiency

Always restrict the repository when you know it. Searching globally is useful only when you genuinely don't know where the change occurred.

4. Pull Requests
get_pr_info
Purpose

Retrieves metadata about a specific pull request.

It provides information such as:

PR title
Description
Branch references
Status
Other PR metadata

It does not provide the actual code diff.

Parameters
Parameter	Type	Required
repository_full_name	string	Yes
pr_number	integer	Yes
Example
get_pr_info(
    repository_full_name="owner/project",
    pr_number=42
)
Use this when

You need basic information about a known PR.

If you need the actual changes, continue with the PR-specific tools.

get_users_recent_prs_in_repo
Purpose

Lists recent pull requests created by the authenticated user in a specific repository.

Parameters
Parameter	Type	Required	Description
repository_full_name	string	Yes	Repository in owner/name format.
limit	integer	No	Maximum PRs returned. Default: 20.
state	string	No	open, closed, or all. Default: all.
include_diff	boolean	No	Include PR diff. Default: false.
include_comments	boolean	No	Include PR comments. Default: false.
Example
get_users_recent_prs_in_repo(
    repository_full_name="owner/project",
    limit=10,
    state="open"
)
Use this when

You want to review the user's own recent PR activity in a repository.

This is particularly useful for:

Reviewing previous work.
Checking active PRs.
Inspecting recent contributions.
Quickly retrieving PRs with their diffs or comments.
Efficiency

Do not request diffs or comments unless you need them. They increase the amount of data returned.

list_pr_changed_filenames
Purpose

Lists every filename changed by a specific pull request.

This is an important discovery step before requesting individual file patches.

Parameters
Parameter	Type	Required
repo_full_name	string	Yes
pr_number	integer	Yes
Example
list_pr_changed_filenames(
    repo_full_name="owner/project",
    pr_number=42
)
Use this when

You need to determine which files changed in a PR.

Important workflow

Before using:

fetch_pr_file_patch

you should first call:

list_pr_changed_filenames

Then pass an exact filename returned by this tool to fetch_pr_file_patch.

Do not guess file paths.

fetch_pr_file_patch
Purpose

Retrieves the patch/diff for one specific changed file in a pull request.

Parameters
Parameter	Type	Required
repo_full_name	string	Yes
pr_number	integer	Yes
path	string	Yes
Example workflow
list_pr_changed_filenames(
    repo_full_name="owner/project",
    pr_number=42
)

Suppose it returns:

src/auth/login.py
src/auth/session.py
tests/test_auth.py

Then:

fetch_pr_file_patch(
    repo_full_name="owner/project",
    pr_number=42,
    path="src/auth/login.py"
)
Use this when

You need to inspect the actual implementation changes made by a PR.

Important limitation

The path must exactly match a path returned by list_pr_changed_filenames.

This tool is not a file-discovery tool.

fetch_pr_comments
Purpose

Retrieves the discussion timeline of a merged PR.

The returned data combines:

Issue comments
Inline review comments
Review submissions

into one normalized timeline.

Parameters
Parameter	Type	Required
repo_full_name	string	Yes
pr_number	integer	Yes
Example
fetch_pr_comments(
    repo_full_name="owner/project",
    pr_number=42
)
Use this when

You need to understand the discussion surrounding a PR.

For example:

Why was this implementation changed?
What feedback did reviewers give?
What issues were discovered during review?
Efficiency

Use this after identifying a relevant PR. Don't retrieve PR discussions for every PR when only the code changes matter.

list_pull_request_reviews
Purpose

Lists review submissions on a pull request.

This provides formal GitHub PR review information.

Parameters
Parameter	Type	Required
repo_full_name	string	Yes
pr_number	integer	Yes
Example
list_pull_request_reviews(
    repo_full_name="owner/project",
    pr_number=42
)
Use this when

You need to determine:

Who reviewed a PR.
What review submissions occurred.
Review-related metadata.
Difference from fetch_pr_comments

list_pull_request_reviews focuses on formal review submissions.

fetch_pr_comments provides the broader PR discussion timeline, including comments and inline feedback.

list_pull_request_review_threads
Purpose

Lists inline review threads on a pull request, including whether each thread has been resolved.

This is particularly useful for understanding code-specific review discussions.

Parameters
Parameter	Type	Required
repo_full_name	string	Yes
pr_number	integer	Yes
Example
list_pull_request_review_threads(
    repo_full_name="owner/project",
    pr_number=42
)
Use this when

You need to inspect:

Inline comments attached to code.
Reviewer feedback.
Whether feedback was resolved.
Discussions around specific code changes.
Difference from list_pull_request_reviews

A review is a formal review submission.

A review thread represents the actual discussion around a particular piece of code.

5. GitHub Actions
fetch_workflow_run_artifacts
Purpose

Retrieves artifacts produced by a specific GitHub Actions workflow run.

Artifacts can contain files generated during CI/CD execution.

Parameters
Parameter	Type	Required	Description
repo_full_name	string	Yes	Repository in owner/name format.
run_id	integer	Yes	GitHub Actions workflow run ID.
name	string	No	Optional artifact-name filter.
Example
fetch_workflow_run_artifacts(
    repo_full_name="owner/project",
    run_id=123456
)

Or:

fetch_workflow_run_artifacts(
    repo_full_name="owner/project",
    run_id=123456,
    name="build-output"
)
Use this when

You need to inspect artifacts produced by CI/CD.

Examples include:

Build outputs
Test reports
Generated files
Deployment artifacts
Limitation

The tool returns the first page of artifacts.

fetch_workflow_run_jobs
Purpose

Retrieves jobs executed as part of a GitHub Actions workflow run.

Parameters
Parameter	Type	Required
repo_full_name	string	Yes
run_id	integer	Yes
Example
fetch_workflow_run_jobs(
    repo_full_name="owner/project",
    run_id=123456
)
Use this when

You need to understand what happened inside a workflow run.

For example:

Which CI job failed?
Did the tests pass?
Which job took the most time?
Important detail

The tool returns jobs from the latest attempt of the workflow run.

fetch_commit_workflow_runs
Purpose

Retrieves GitHub Actions workflow runs associated with a specific commit.

The connector currently focuses on workflow runs triggered by pull requests.

Parameters
Parameter	Type	Required
repo_full_name	string	Yes
commit_sha	string	Yes
Example
fetch_commit_workflow_runs(
    repo_full_name="owner/project",
    commit_sha="a1b2c3d4..."
)
Use this when

You want to answer questions such as:

Did CI run for this commit?
Which workflow runs were triggered?
What happened to this commit's PR checks?
Typical workflow
Commit SHA
    ↓
fetch_commit_workflow_runs
    ↓
Workflow run ID
    ↓
fetch_workflow_run_jobs
    ↓
Inspect individual jobs
    ↓
fetch_workflow_run_artifacts
    ↓
Inspect generated artifacts
Efficient Tool Selection

A good GitHub agent should avoid blindly calling every tool. The tools form several natural workflows.

Repository discovery

When you don't know what repositories are available:

list_repositories

When you know the relationship you care about:

list_repositories_by_affiliation

When investigating GitHub App access:

list_installations
        ↓
list_repositories_by_installation

When investigating organization membership:

list_user_orgs

or, when membership details matter:

list_user_org_memberships
Issue investigation

For a quick overview:

list_recent_issues

For targeted investigation:

search_issues

A good rule is:

Recent issues → list_recent_issues; specific issue discovery → search_issues.

Commit investigation

For recent commits:

search_commits(
    query="",
    repository_full_name="owner/repo"
)

For a particular change:

search_commits(
    query="authentication",
    repository_full_name="owner/repo"
)
Pull Request Investigation

For a known PR:

get_pr_info

Then, depending on what you need:

Need changed files
list_pr_changed_filenames
Need actual code changes
list_pr_changed_filenames
        ↓
fetch_pr_file_patch
Need review feedback
list_pull_request_reviews
Need inline code discussions
list_pull_request_review_threads
Need the complete discussion timeline
fetch_pr_comments

This separation matters because requesting everything at once creates unnecessary data and makes analysis slower.

GitHub Actions Investigation

For a commit:

fetch_commit_workflow_runs

For a known workflow run:

fetch_workflow_run_jobs

For generated files:

fetch_workflow_run_artifacts

The efficient investigation chain is:

Commit
  │
  ▼
Workflow Runs
  │
  ▼
Workflow Run
  │
  ├──► Jobs
  │
  └──► Artifacts
Important Limitations

These 20 tools provide strong GitHub metadata, issue, PR, commit, review, and Actions capabilities, but they are not a complete GitHub repository editor.

In particular, the currently available toolset does not expose a general-purpose operation for:

Read arbitrary repository file
Write repository file
Create commit
Push changes
Create branch
Merge pull request

For PR code inspection, the available workflow is specifically:

PR
 ↓
list_pr_changed_filenames
 ↓
fetch_pr_file_patch

So an agent should never assume that fetch_pr_file_patch can be used to retrieve an arbitrary file. It only works for a validated file that the PR actually changed.

Quick Reference
Tool	Primary purpose
list_repositories	Discover accessible repositories
list_repositories_by_affiliation	Find repositories by user affiliation
list_repositories_by_installation	Find repositories accessible through an App installation
list_installations	Find GitHub App installations
list_installed_accounts	Find accounts where the App is installed
list_user_orgs	List user's organizations
list_user_org_memberships	Get organization membership information
list_recent_issues	Get recent issues
search_issues	Search/filter issues
search_commits	Search or list commits
get_pr_info	Get PR metadata
get_users_recent_prs_in_repo	Get user's recent PRs
list_pr_changed_filenames	Find files changed by a PR
fetch_pr_file_patch	Inspect a specific PR file's diff
fetch_pr_comments	Get PR discussion timeline
list_pull_request_reviews	Get formal PR reviews
list_pull_request_review_threads	Get inline review discussions
fetch_workflow_run_artifacts	Get Actions artifacts
fetch_workflow_run_jobs	Get Actions jobs
fetch_commit_workflow_runs	Find Actions runs for a commit
Core principle

Use the smallest tool that answers the question. Start with discovery, narrow to the relevant repository/PR/run, and only then retrieve detailed information. This keeps GitHub operations faster and gives the agent much less irrelevant data to process.