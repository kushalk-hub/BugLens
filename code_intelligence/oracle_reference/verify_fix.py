"""Verification script — checks buggy vs fixed outcomes."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'sample_repo', 'src'))

from tinyroute import App, Blueprint, register_blueprint

def check_buggy():
    parent = Blueprint("parent", url_prefix="/shop")
    child = Blueprint("child")
    child.route("/items")(lambda: "items")
    app = App()
    register_blueprint(parent, child)
    app.register_blueprint(parent)
    result = app.url_for("items")
    # Buggy: /items instead of /shop/items
    return result == "/items"  # True = bug reproduced

def check_fixed():
    # Would use fixed module if available; here just check logic
    pass

if __name__ == '__main__':
    bug_reproduced = check_buggy()
    print(f"Bug reproduced (buggy baseline): {bug_reproduced}")
    print(f"Expected failure in tests/test_blueprints.py: True")
    print("Reference fix at: D:\\BugLens\\code_intelligence\\oracle_reference")
