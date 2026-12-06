"""
Hand-label a check sheet in the terminal, one permit at a time.

    python3 label_check.py results/2000/check_sheet.csv        # all unlabeled permits
    python3 label_check.py results/2000/check_sheet.csv 30     # or just the next 30

Keys:  y = Yes   n = No   ? = Not sure   b = go back one   q = quit
Every answer is saved right away, so you can quit and pick up later.
The rules' and model's answers are never shown.
"""
import shutil
import sys
import textwrap

import pandas as pd

ANSWER = {'y': 'Yes', 'n': 'No', '?': 'Not sure'}
GUIDE = """\
ADU-related? Yes: the work is for an ADU/JADU or a second unit on the lot (often called second unit,
             2nd unit, granny unit, in-law unit, guest house in 2000): building, converting, legalizing,
             remodeling, repairing or demolishing one, or a trade/revision permit for one.
             No:  ADU only in a permit-type menu, the unit is on a separate permit, or it's the main house.
Detached?    Yes: the unit is its own building, separate from the main house.
             ? = Not sure when the text doesn't let you decide (add a note)."""


def ask(prompt, allowed):
    while True:
        a = input(prompt).strip().lower()
        if a in allowed:
            return a
        print(f'   Please type one of: {" ".join(allowed)}')


def show(row, i, total, cols):
    width = min(shutil.get_terminal_size((100, 20)).columns, 110) - 4
    wrap = lambda t: textwrap.fill(str(t), width, initial_indent='    ', subsequent_indent='    ')
    print('\033[2J\033[H', end='')
    print(GUIDE)
    print('-' * width)
    where = ', '.join(str(row[c]) for c in ('county', 'month') if c in cols and str(row[c]).strip())
    print(f'Permit {i} of {total}   (check_id {row["check_id"]}{", " + where if where else ""})\n')
    for label, col in (('PROJECT NAME', 'PROJECTNAME'), ('DESCRIPTION', 'DESCRIPTION'),
                       ('TYPE', 'TYPE'), ('SUBTYPE', 'SUBTYPE')):
        text = row[col] if str(row[col]).strip() else '(blank)'
        print(f'  {label}:')
        print(wrap(text[:1500]))
    jv = pd.to_numeric(row.get('JOBVALUE', ''), errors='coerce')
    print(f'  JOB VALUE:  {"(blank)" if pd.isna(jv) else f"${jv:,.0f}"}\n')


if __name__ == '__main__':
    sheet = sys.argv[1]
    limit = int(sys.argv[2]) if len(sys.argv) > 2 else None
    df = pd.read_csv(sheet, dtype=str, keep_default_na=False)
    todo = [i for i in df.index if df.at[i, 'my_adu'].strip() == ''][:limit]
    if not todo:
        sys.exit('Every permit on the sheet is already labeled.')

    pos = 0
    try:
        while pos < len(todo):
            i = todo[pos]
            show(df.loc[i], pos + 1, len(todo), df.columns)
            a = ask('  ADU-related?  [y / n / ? / b=back / q=quit]  ', ['y', 'n', '?', 'b', 'q'])
            if a == 'q':
                break
            if a == 'b':
                pos = max(pos - 1, 0)
                continue
            df.at[i, 'my_adu'] = ANSWER[a]
            df.at[i, 'my_detached'] = ''
            if a == 'y':
                df.at[i, 'my_detached'] = ANSWER[ask('  Detached?  [y / n / ?]  ', ['y', 'n', '?'])]
            note = input('  Note (optional, Enter to skip): ').strip()
            if note:
                df.at[i, 'notes'] = note
            df.to_csv(sheet, index=False)
            pos += 1
    except (KeyboardInterrupt, EOFError):
        print()
    done = (df['my_adu'].str.strip() != '').sum()
    print(f'\nSaved. {done} of {len(df)} permits on the sheet are labeled.')
