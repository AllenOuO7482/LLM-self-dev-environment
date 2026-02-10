import sys
import inspect
import os
import ast
import subprocess
import requests
from typing import Optional
from bs4 import BeautifulSoup
import time

try:
    from selenium import webdriver
    from selenium.webdriver.chrome.options import Options
    use_selenium = True
except ImportError:
    # selenium is not installed, use requests instead
    use_selenium = False

from config import CUR_DIR
from tools.files import _resolve_path
from tools.safety import is_safe_path

CUSTOM_FUNCTIONS_FILE = os.path.join(CUR_DIR, "runtime", "custom_functions.py")

def add_custom_function(content: str) -> None:
    """
    Add a custom function to the agent.
    Args:
        content (str): function content.
    Example:
        def add(a, b):
            return a + b
    """
    try:
        # Validate syntax
        ast.parse(content)
        
        with open(CUSTOM_FUNCTIONS_FILE, "r", encoding="utf-8") as f:
            lines = f.readlines()
            
        insert_pos = -1
        for i, line in enumerate(lines):
            if line.strip() == "import sys":
                if i + 1 < len(lines) and lines[i+1].strip() == "import inspect":
                    insert_pos = i
                    break
        
        if insert_pos != -1:
            lines.insert(insert_pos, "\n" + content + "\n")
            with open(CUSTOM_FUNCTIONS_FILE, "w", encoding="utf-8") as f:
                f.writelines(lines)
        else:
            with open(CUSTOM_FUNCTIONS_FILE, "a", encoding="utf-8") as f:
                f.write("\n\n" + content + "\n")

        print(f"Added custom function to {CUSTOM_FUNCTIONS_FILE}")
    except SyntaxError as e:
        print(f"Error adding function: Syntax Invalid - {e}")
    except Exception as e:
        print(f"Error adding function: {e}")

def delete_custom_function(name: str) -> None:
    """
    Delete a custom function from the agent.
    Args:
        name (str): function name.
    """
    if not os.path.exists(CUSTOM_FUNCTIONS_FILE):
        return

    try:
        with open(CUSTOM_FUNCTIONS_FILE, "r", encoding="utf-8") as f:
            lines = f.readlines()
            content = "".join(lines)
            
        tree = ast.parse(content)
        
        target_node = None
        for node in tree.body:
            if isinstance(node, ast.FunctionDef) and node.name == name:
                target_node = node
                break
        
        if not target_node:
            print(f"Function '{name}' not found.")
            return

        # Calculate line ranges (1-indexed to 0-indexed)
        # Identify start and end lines
        start_line = target_node.lineno - 1
        end_line = target_node.end_lineno
        
        # Remove lines
        new_lines = lines[:start_line] + lines[end_line:]
        
        with open(CUSTOM_FUNCTIONS_FILE, "w", encoding="utf-8") as f:
            f.writelines(new_lines)
            
        print(f"Deleted function '{name}'.")

    except Exception as e:
        print(f"Error deleting function: {e}")

def list_custom_functions() -> str:
    """
    Returns:
        str: list in string format of custom function names.
    """
    if not os.path.exists(CUSTOM_FUNCTIONS_FILE):
        return "No custom functions found."
        
    try:
        with open(CUSTOM_FUNCTIONS_FILE, "r", encoding="utf-8") as f:
            content = f.read()
            
        tree = ast.parse(content)
        return "Available custom functions:\n\n" + "\n".join([node.name for node in tree.body if isinstance(node, ast.FunctionDef)])

    except Exception as e:
        print(f"Error listing functions: {e}")
        return "Error listing functions."

def list_files_structure(root_path: Optional[str] = "workspace") -> str:
    """
    List files in a directory.
    Args:
        root_path (str, optional): directory path. Defaults to "workspace".
    Returns:
        str: readable files structure.
    """
    try:
        full_path = _resolve_path(root_path)
        
        if not is_safe_path(full_path):
            return "Error: Path is not safe to access."
            
        if not os.path.exists(full_path):
            return "Error: Path does not exist."

        structure = []
        for root, dirs, files in os.walk(full_path):
            level = root.replace(full_path, '').count(os.sep)
            indent = '\t' * level
            structure.append(f"{indent}{os.path.basename(root)}/")
            subindent = '\t' * (level + 1)
            for f in files:
                structure.append(f"{subindent}{f}")
                
        return "\n".join(structure)

    except Exception as e:
        return f"Error listing structure: {e}"

def search(query: str) -> str:
    """
    Search for information on the web using DuckDuckGo HTML.
    Args:
        query (str): search query.
    """
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
        }
        url = "https://html.duckduckgo.com/html/"
        data = {'q': query}
        
        response = requests.post(url, data=data, headers=headers)
        
        if response.status_code != 200:
            return f"Search failed with status code {response.status_code}"

        soup = BeautifulSoup(response.text, 'html.parser')
        
        results = []
        # DuckDuckGo HTML structure usually has results in .result
        for i, result in enumerate(soup.find_all('div', class_='result'), 1):
            if i > 5: break # limit to 5 results
            title_tag = result.find('a', class_='result__a')
            snippet_tag = result.find('a', class_='result__snippet')
            
            if title_tag and snippet_tag:
                title = title_tag.get_text(strip=True)
                link = title_tag['href']
                snippet = snippet_tag.get_text(strip=True)
                results.append(f"{i}. {title}\n   Link: {link}\n   Snippet: {snippet}\n")
        
        if not results:
            return "After search, no results found."
            
        return "After search, here are the results:\n\n" + "\n".join(results)
    
    except Exception as e:
        return f"An error occurred during searching: {e}"

def extract_url(url: str) -> str:
    """
    Extract content from a url.
    Args:
        url (str): target url.
    """
    content_html = None
    selenium_error = None
    if use_selenium:
        options = Options()
        # "Hide" the window using headless mode
        options.add_argument("--headless=new") 
        options.add_argument("--disable-gpu")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage") # to avoid memory leak
        options.add_argument("--window-size=1920,1080")
        options.add_argument("--log-level=3")
    
        driver = webdriver.Chrome(options=options)
        try:
            driver.set_page_load_timeout(30)
            driver.get(url)
            # Wait briefly for dynamic content
            driver.implicitly_wait(2)
            time.sleep(1) 
            content_html = driver.page_source
        finally:
            driver.quit()
    
    # Fallback to requests if Selenium failed
    if not content_html:
        try:
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
            }
            response = requests.get(url, headers=headers, timeout=10)
            
            if response.status_code != 200:
                msg = f"Error: Failed to fetch URL. Status code: {response.status_code}"
                if selenium_error:
                    msg += f"\n(Selenium attempt failed: {selenium_error})"
                return msg
                
            content_html = response.text
        except Exception as e:
            msg = f"Error extracting URL content: {e}"
            if selenium_error:
                msg += f"\n(Selenium attempt failed: {selenium_error})"
            return msg

    try:
        soup = BeautifulSoup(content_html, 'html.parser')
        
        # Remove unwanted elements
        for script in soup(["script", "style", "nav", "footer", "header", "noscript", "iframe", "svg", "button", "input", "form"]):
            script.decompose()

        # Remove elements with specific classes/ids often used for non-content
        unwanted_classes = ['sidebar', 'menu', 'ads', 'advertisement', 'promo', 'social', 'widget', 'cookie', 'popup', 'modal']
        for tag in soup.find_all(True):
            try:
                classes = tag.get('class', [])
                if classes:
                    if any(x in ' '.join(classes).lower() for x in unwanted_classes):
                        tag.decompose()
                
                # Check ID as well
                tag_id = tag.get('id', '').lower()
                if any(x in tag_id for x in unwanted_classes):
                    tag.decompose()
            except AttributeError:
                pass

        # Extract text with simple formatting
        lines = []
        
        title = soup.title.string if soup.title else 'No Title'
        lines.append(f"# {title.strip()}\n")
        
        # Determine main content area (heuristic)
        main_content = soup.find('main') or soup.find('article') or soup.find('div', id='content') or soup.find('div', class_='content') or soup.body
        
        if not main_content:
            return "Error: Could not find main content."

        for element in main_content.find_all(['p', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'li', 'blockquote']):
            text = element.get_text(strip=True)
            if not text:
                continue
                
            if element.name.startswith('h'):
                lines.append(f"\n### {text}\n")
            elif element.name == 'li':
                lines.append(f"- {text}")
            elif element.name == 'blockquote':
                lines.append(f"> {text}")
            else:
                lines.append(text + "\n")
                
        content = "\n".join(lines)
        return f"Content extracted from {url}:\n\n{content[:5000]}..." if len(content) > 5000 else f"Content extracted from {url}:\n\n{content}"

    except Exception as e:
        return f"Error processing URL content: {e}"
        
# ==========================================

def run_python(file_path: str, timeout=30) -> str:
    """
    Run a python file.
    Args:
        file_path (str)
        timeout (float): default 30s
    """
    try:
        full_path = _resolve_path(file_path)
        
        if not is_safe_path(full_path):
            return "Error: Path is not safe to execute."
            
        if not os.path.exists(full_path):
            return "Error: File does not exist."
            
        # Run subprocess
        result = subprocess.run(
            [sys.executable, full_path],
            capture_output=True,
            text=True,
            timeout=timeout
        )
        
        output = f"STDOUT:\n{result.stdout}\n"
        if result.stderr:
            output += f"\nSTDERR:\n{result.stderr}"

        return output
        
    except subprocess.TimeoutExpired:
        return "Error: Execution timed out."
    except Exception as e:
        return f"Error running python file: {e}"

def run_terminal(command: str, timeout=30) -> str:
    """
    Run a terminal command. (e.g. pip install, npm install, etc.)
    Args:
        command (str)
        timeout (float): default 30s
    """
    try:
        result = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            timeout=timeout # 30 seconds timeout
        )
        
        output = f"STDOUT:\n{result.stdout}\n"
        if result.stderr:
            output += f"\nSTDERR:\n{result.stderr}"

        return output
        
    except subprocess.TimeoutExpired:
        return "Error: Execution timed out."
    except Exception as e:
        return f"Error running terminal command: {e}"

def terminate() -> None:
    """
    ### IMPORTANT ###
    When the task is completed, call this function to terminate.
    """
    print("Terminating agent...")
    sys.exit(0)

module = sys.modules['tools.basics']
functions = inspect.getmembers(
    module, 
    predicate=lambda x: inspect.isfunction(x) and not (
        x.__name__.startswith('_') or 
        x.__name__.startswith('is')
    )
)

functions_dict = {}
for func in functions:
    functions_dict[func[0]] = func[1]