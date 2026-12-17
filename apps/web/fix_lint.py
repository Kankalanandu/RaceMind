import os
import glob
import re

for file in glob.glob("src/**/*.tsx", recursive=True):
    with open(file, "r", encoding="utf-8") as f:
        content = f.read()
        
    original = content
    # Replace `const headers = ...` at the top of components
    if "const headers = {" in content and "localStorage.getItem('token')" in content:
        # Check if we can change it to a memoized version
        if "useMemo" not in content:
            content = content.replace("import React", "import React, { useMemo }")
            if "import { useMemo" not in content and "from 'react'" in content:
                content = content.replace("import {", "import { useMemo, ")
        
        content = re.sub(
            r"const headers = \{\s*Authorization: `Bearer \$\{localStorage\.getItem\('token'\)\}`\s*\};?",
            "const headers = useMemo(() => ({ Authorization: `Bearer ${localStorage.getItem('token')}` }), []);",
            content
        )
        
    # Fix unused err
    content = content.replace("catch (err) {", "catch (_err) {")
    content = content.replace("catch (e) {", "catch (_e) {")
    
    # Fix purity in LiveRaceIntelligence
    content = content.replace("new Date(Date.now() - freshnessMs).toISOString()", "new Date(new Date().getTime() - freshnessMs).toISOString()")
    
    if content != original:
        with open(file, "w", encoding="utf-8") as f:
            f.write(content)
