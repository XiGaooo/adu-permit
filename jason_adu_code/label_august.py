"""
Hand-label the August check sheet in the terminal, one permit at a time.

    python3 label_august.py          # label the next 30 unlabeled permits
    python3 label_august.py 10       # or any number

Keys:  y = Yes   n = No   ? = Not sure   b = go back one   q = quit
Every answer is saved right away to results/aug_check_sheet.csv, so you can quit
and pick up later. The rules' and model's answers are never shown.
When you're done:  python3 score_check.py
"""
import shutil
import sys
import textwrap

import pandas as pd

SHEET = 'results/aug_check_sheet.csv'
ANSWER = {'y': 'Yes', 'n': 'No', '?': 'Not sure'}
GUIDE = """\
ADU?      Yes: the work is for an ADU or JADU: building, converting, legalizing, remodeling,
          repairing or demolishing one, or a trade/revision/address permit for one.
          No:  "ADU" only in a permit-type menu, the ADU is on a separate permit, or it was
          removed from the scope.
Detached? Yes: the ADU is its own building, separate from the main house.
          ? = Not sure when the text doesn't let you decide (add a note)."""


def ask(prompt, allowed):
    while True:
        a = input(prompt).strip().lower()
        if a in allowed:
            return a
        print(f'   Please type one of: {" ".join(allowed)}')


def show(row, i, total):
    width = min(shutil.get_terminal_size((100, 20)).columns, 110) - 4
    wrap = lambda t: textwrap.fill(str(t), width, initial_indent='    ', subsequent_indent='    ')
    jv = pd.to_numeric(row['JOBVALUE'], errors='coerce')
    print('\033[2J\033[H', end='')                       # clear the screen
    print(GUIDE)
    print('-' * width)
    print(f'Permit {i} of {total}   (check_id {row["check_id"]}, {row["COUNTYNAME"]})\n')
    for label, col in (('PROJECT NAME', 'PROJECTNAME'), ('DESCRIPTION', 'DESCRIPTION'),
                       ('TYPE', 'TYPE'), ('SUBTYPE', 'SUBTYPE')):
        text = row[col] if str(row[col]).strip() else '(blank)'
        print(f'  {label}:')
        print(wrap(text[:1500]))
    print(f'  JOB VALUE:  {"(blank)" if pd.isna(jv) else f"${jv:,.0f}"}\n')


if __name__ == '__main__':
    limit = int(sys.argv[1]) if len(sys.argv) > 1 else 30
    df = pd.read_csv(SHEET, dtype=str, keep_default_na=False)
    todo = [i for i in df.index if df.at[i, 'my_adu'].strip() == ''][:limit]
    if not todo:
        print('Every permit on the sheet is already labeled. Run: python3 score_check.py')
        sys.exit()

    pos = 0
    try:
        while pos < len(todo):
            i = todo[pos]
            show(df.loc[i], pos + 1, len(todo))
            a = ask('  Is it an ADU?  [y / n / ? / b=back / q=quit]  ', ['y', 'n', '?', 'b', 'q'])
            if a == 'q':
                break
            if a == 'b':
                pos = max(pos - 1, 0)
                continue
            df.at[i, 'my_adu'] = ANSWER[a]
            df.at[i, 'my_detached'] = ''
            if a == 'y':
                d = ask('  Is it detached?  [y / n / ?]  ', ['y', 'n', '?'])
                df.at[i, 'my_detached'] = ANSWER[d]
            note = input('  Note (optional, Enter to skip): ').strip()
            if note:
                df.at[i, 'notes'] = note
            df.to_csv(SHEET, index=False)                   # save after every permit
            pos += 1
    except (KeyboardInterrupt, EOFError):
        print()

    done = (df['my_adu'].str.strip() != '').sum()
    print(f'\nSaved. {done} of {len(df)} permits on the sheet are labeled.')
    print('To see how the rules and model did:  python3 score_check.py')
