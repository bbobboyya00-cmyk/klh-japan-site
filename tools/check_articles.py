"""Check public Hugo Markdown before publishing, using the Python standard library."""
from pathlib import Path
import re
import sys

def problems(path, body):
    if re.search(r'(?im)^\s*(?:<b>)?["\x27]?meta_description["\x27]?(?:</b>)?\s*:', body) or re.match(r'\s*(?:```json\s*)?\{\s*"(?:title|content)"\s*:', body):
        yield "generator metadata in body"
    if path.name.endswith('.en.md') and len(re.findall('[ぁ-んァ-ヶ]', body)) > 20:
        yield "check untranslated Japanese text"
    start = 0
    for line_number, line in enumerate(body.splitlines(),1):
        line = line.strip()
        if line.startswith('```') and not line.startswith('````'):
            if not start:
                start = line_number
                content = False
            elif line != '```':
                yield f"nested code fence near body line {line_number}"
            else:
                if not content:
                    yield f"empty code block near body line {start}"
                start = 0
        elif start and line:
            if re.search(r'&(?:lt|gt|amp);',line):
                yield f"check encoded operator near body line {line_number}"
            content = True
    if start:
        yield f"unclosed code block near body line {start}"

def main():
    count = errors = 0
    for path in sorted((Path(__file__).resolve().parents[1] / 'content/posts').rglob('*.md')):
        text = path.read_text(encoding='utf-8-sig')
        parts = re.split(r'(?m)^---[ \t]*$', text, maxsplit=2)
        if len(parts) != 3 or parts[0].strip():
            print(path, "expected YAML front matter")
            errors += 1
            continue
        if re.search(r'(?im)^draft:\s*true\b', parts[1]):
            continue
        count += 1
        for message in problems(path, parts[2]):
            print(path, message)
            errors += 1
    print(f"Checked {count} articles, {errors} issues")
    return int(bool(errors) or not count)

if __name__ == '__main__':
    sys.exit(main())
