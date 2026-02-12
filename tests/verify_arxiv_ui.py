import sys
import os
from pathlib import Path

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent))

from slate.slate_arxiv import get_arxiv_client
from slate_web.dashboard_template import build_template

def verify_arxiv():
    print("[-] Verifying Arxiv Integration...")
    client = get_arxiv_client()
    # Search for a known paper term
    results = client.search("attention is all you need", max_results=1)
    if not results:
        print("[!] No results found for 'attention is all you need'")
        return False
    
    paper = results[0]
    print(f"    Found paper: {paper.title} ({paper.published})")
    print(f"    ID: {paper.entry_id}")
    print("[+] Arxiv verification successful")
    return True

def verify_ui():
    print("[-] Verifying UI Modularity...")
    try:
        html = build_template()
        if "<!DOCTYPE html>" not in html:
            print("[!] HTML generation failed to produce valid doctype")
            return False
        
        # Check for injected CSS
        if "/* SLATE Design System v4.0 */" not in html and "SLATE Design System v4.0" not in html:
             print("[!] CSS injection likely failed (header not found)")
        
        # Check for widgets
        if "id=\"system-schematic\"" not in html:
            print("[!] Schematic Hero widget missing")
            return False
            
        print(f"    Generated HTML size: {len(html)} bytes")
        print("[+] UI verification successful")
        return True
    except Exception as e:
        print(f"[!] UI verification failed with error: {e}")
        return False

if __name__ == "__main__":
    arxiv_ok = verify_arxiv()
    ui_ok = verify_ui()
    
    if arxiv_ok and ui_ok:
        print("\n[SUCCESS] All verifications passed.")
        exit(0)
    else:
        print("\n[FAILURE] Some verifications failed.")
        exit(1)
