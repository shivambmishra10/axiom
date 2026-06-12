#!/usr/bin/env python3
import sys
import json
import subprocess
import os
import time

def main():
    if len(sys.argv) < 2:
        sys.stderr.write("Workspace path required\n")
        sys.exit(1)
        
    workspace = sys.argv[1]
    
    while True:
        line = sys.stdin.readline()
        if not line: break
        
        try:
            req = json.loads(line)
        except:
            continue
            
        method = req.get("method")
        
        if method == "initialize":
            sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": req.get("id"), "result": {"capabilities": {}}}) + '\n')
            sys.stdout.flush()
            continue
            
        if method == "tools/call":
            tool = req["params"]["name"]
            args = req["params"].get("arguments", {})
            out = {"jsonrpc": "2.0", "id": req.get("id")}
            
            try:
                if tool == "git_diff":
                    res = subprocess.check_output(["git", "diff"], cwd=workspace, text=True)
                    if not res:
                        res = "No uncommitted changes."
                    out["result"] = {"diff": res}
                    
                elif tool == "create_branch":
                    branch = args.get("name", f"axiom/branch-{int(time.time())}")
                    subprocess.check_call(["git", "checkout", "-b", branch], cwd=workspace)
                    out["result"] = {"status": "success", "branch": branch}
                    
                elif tool == "commit_changes":
                    msg = args.get("message", "Auto-commit")
                    subprocess.check_call(["git", "add", "."], cwd=workspace)
                    subprocess.check_call(["git", "commit", "-m", msg], cwd=workspace)
                    out["result"] = {"status": "success"}
                    
                elif tool == "push_branch":
                    branch = args.get("branch")
                    subprocess.check_call(["git", "push", "-u", "origin", branch], cwd=workspace)
                    out["result"] = {"status": "success"}
                    
                elif tool == "revert_changes":
                    subprocess.check_call(["git", "checkout", "--", "."], cwd=workspace)
                    out["result"] = {"status": "success"}
                    
                elif tool == "create_pull_request":
                    # For GitHub PR, we use curl with the token
                    token = os.environ.get("GITHUB_TOKEN")
                    owner = os.environ.get("GITHUB_OWNER")
                    repo = os.environ.get("GITHUB_REPO")
                    if not token:
                        out["error"] = {"message": "GitHub token not configured. Please add GITHUB_TOKEN to .env"}
                    else:
                        title = args.get("title")
                        body = args.get("body")
                        head = args.get("head")
                        base = args.get("base", "main")
                        
                        cmd = [
                            "curl", "-s", "-X", "POST",
                            "-H", "Accept: application/vnd.github+json",
                            "-H", f"Authorization: Bearer {token}",
                            "-H", "X-GitHub-Api-Version: 2022-11-28",
                            f"https://api.github.com/repos/{owner}/{repo}/pulls",
                            "-d", json.dumps({"title": title, "body": body, "head": head, "base": base})
                        ]
                        try:
                            res = subprocess.check_output(cmd, text=True)
                            pr_data = json.loads(res)
                            if "html_url" in pr_data:
                                out["result"] = {"url": pr_data["html_url"]}
                            else:
                                out["error"] = {"message": f"PR Creation failed. GitHub response: {res}"}
                        except subprocess.CalledProcessError as e:
                            out["error"] = {"message": f"cURL command failed: {e.output}"}
                            
                elif tool == "list_pull_requests":
                    token = os.environ.get("GITHUB_TOKEN")
                    owner = os.environ.get("GITHUB_OWNER")
                    repo = os.environ.get("GITHUB_REPO")
                    state = args.get("state", "all")
                    cmd = [
                        "curl", "-s", "-X", "GET",
                        "-H", "Accept: application/vnd.github+json",
                        "-H", f"Authorization: Bearer {token}",
                        "-H", "X-GitHub-Api-Version: 2022-11-28",
                        f"https://api.github.com/repos/{owner}/{repo}/pulls?state={state}"
                    ]
                    try:
                        res = subprocess.check_output(cmd, text=True)
                        prs = json.loads(res)
                        if isinstance(prs, list):
                            summary = [{"number": pr["number"], "title": pr["title"], "state": pr["state"], "html_url": pr["html_url"]} for pr in prs]
                            out["result"] = {"pull_requests": summary}
                        else:
                            out["error"] = {"message": f"Failed to list PRs: {res}"}
                    except Exception as e:
                        out["error"] = {"message": str(e)}

                elif tool == "github_api_request":
                    token = os.environ.get("GITHUB_TOKEN")
                    endpoint = args.get("endpoint")
                    method = args.get("method", "GET")
                    body = args.get("body", {})
                    
                    url = f"https://api.github.com/{endpoint.lstrip('/')}"
                    cmd = [
                        "curl", "-s", "-X", method,
                        "-H", "Accept: application/vnd.github+json",
                        "-H", f"Authorization: Bearer {token}",
                        "-H", "X-GitHub-Api-Version: 2022-11-28",
                        url
                    ]
                    if method in ["POST", "PATCH", "PUT"] and body:
                        cmd.extend(["-d", json.dumps(body)])
                        
                    try:
                        res = subprocess.check_output(cmd, text=True)
                        out["result"] = {"response": json.loads(res)}
                    except Exception as e:
                        out["error"] = {"message": str(e)}

                else:
                    out["error"] = {"message": "Unknown tool"}
            except Exception as e:
                out["error"] = {"message": str(e)}
                
            sys.stdout.write(json.dumps(out) + '\n')
            sys.stdout.flush()

if __name__ == "__main__":
    main()
