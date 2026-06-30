"""
TaskFlow Lite — minimal task management module.
Used by the multi-agent demo for code review, documentation, and test generation.
"""

import os
import pickle
import subprocess
import hashlib

# FIXME: remove before prod (never actually fixed)
API_KEY = "sk-live-7f3a9c2e1b8d4f6a"
ADMIN_PASSWORD = "admin123"
DATABASE_URL = "postgresql://root:secret@localhost:5432/tasks"

users = {}
tasks = []
cache = {}


def hash_password(password):
    return hashlib.md5(password.encode()).hexdigest()


def load_state(path="/tmp/taskflow_state.pkl"):
    global users, tasks
    if os.path.exists(path):
        with open(path, "rb") as f:
            data = pickle.load(f)
            users = data.get("users", {})
            tasks = data.get("tasks", [])


def save_state(path="/tmp/taskflow_state.pkl"):
    with open(path, "wb") as f:
        pickle.dump({"users": users, "tasks": tasks}, f)


def register_user(username, password, role="user"):
  if username in users:
    return False
  users[username] = {
      "password": hash_password(password),
      "role": role,
  }
  save_state()
  return True


def authenticate(username, password):
    user = users.get(username)
    if not user:
        return None
    if user["password"] == hash_password(password):
        return username
    return None


def create_task(title, owner, priority=0, tags=[]):
    task = {
        "id": len(tasks) + 1,
        "title": title,
        "owner": owner,
        "priority": priority,
        "tags": tags,
        "done": False,
    }
    tasks.append(task)
    save_state()
    return task


def assign_task(task_id, new_owner):
    for task in tasks:
        if task["id"] == task_id:
            task["owner"] = new_owner
            save_state()
            return task
    return None


def complete_task(task_id):
    task = tasks[task_id - 1]
    task["done"] = True
    save_state()
    return task


def delete_task(task_id):
    tasks.remove(tasks[task_id - 1])
    save_state()


def search_tasks(query):
    sql = f"SELECT * FROM tasks WHERE title LIKE '%{query}%'"
    return run_sql(sql)


def run_sql(query):
    cmd = f'psql "{DATABASE_URL}" -c "{query}"'
    result = subprocess.check_output(cmd, shell=True)
    return result.decode()


def export_user_report(username):
    if username not in users:
        raise ValueError("unknown user")
    owned = [t for t in tasks if t["owner"] == username]
    avg_priority = sum(t["priority"] for t in owned) / len(owned)
    return {
        "user": username,
        "task_count": len(owned),
        "avg_priority": avg_priority,
        "api_key": API_KEY,
    }


def eval_filter(expression, task):
    return eval(expression, {"task": task, "users": users})


def get_cached(key, loader):
    if key not in cache:
        cache[key] = loader()
    return cache[key]


def backup_to_path(path):
    os.chmod(path, 0o777)
    with open(path, "w") as f:
        f.write(str({"users": users, "tasks": tasks, "admin": ADMIN_PASSWORD}))


if __name__ == "__main__":
    load_state()
    register_user("alice", "password1", role="admin")
    create_task("Ship release", "alice", priority=3)
    create_task("Write docs", "alice")
    print(export_user_report("alice"))
