"""Record the lead's real submission evidence outside Git, after the official cutoff."""
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json
import sys

from eval.release import gate


def ask(label):
    value = input(label + ': ').strip()
    gate.need(value, 'Required field missing')
    return value


def main():
    gate.need(sys.stdin.isatty(), 'Interactive lead required')
    head, tag = gate.repo()
    root = gate.ROOT
    journal = gate.journal(root)
    gate.need(not root.is_symlink() and not journal.is_symlink(), 'Linked release directory')
    gate.need(not journal.exists() or not any(journal.iterdir()), 'Existing attempt')
    for name in ('receipt.json', 'approval.json'):
        gate.need(not (root / name).exists(), 'Existing evidence. Review before proceeding.')
    print('Use the organizer receipt and UTC dates in YYYY-MM-DDTHH:MM:SSZ form.')
    gate.need(ask('Full submitted Git commit') == head, 'Submission differs from HEAD')
    receipt = dict(commit=head, submitted=True, receipt_id=ask('Receipt ID'),
                   organizer=ask('Organizer'), submitted_utc=ask('Submission UTC'),
                   cutoff_utc=ask('Official cutoff UTC'))
    raw = json.dumps(receipt, indent=2).encode()
    cutoff = datetime.fromisoformat(receipt['cutoff_utc'])
    gate.need(cutoff <= datetime.now(timezone.utc), 'Organizer cutoff is in the future')
    expires = ask('Approval expiry UTC')
    path = Path(ask('Absolute path to the original metadata gzip, without quotes'))
    gate.need(path.is_absolute() and path.is_file(), 'Missing absolute archive path')
    model = json.loads(Path('config/llm.yaml').read_bytes())['model']
    print('Approve 200 paid requests to', model, 'for the submitted commit', head)
    print('Confirm team and operator approval, data sharing, policy and provider clearance,')
    print('current pricing and the redaction procedure. Check individual titles in preflight.')
    gate.need(ask('Type APPROVE only if all checks hold') == 'APPROVE', 'Cancelled')
    now = datetime.now(timezone.utc)
    approval = dict(commit=head, tag_object=tag, receipt_sha256=gate.checksum(raw),
                    organizer_cutoff=receipt['cutoff_utc'], approved_utc=now.strftime('%Y-%m-%dT%H:%M:%SZ'),
                    expires_utc=expires, archive=str(path), model=model, authorized_requests=200,
                    authorized=True, operator_approved=True, sharing_approved=True, policy_approved=True,
                    provider_approved=True, price_checked=True, redaction_reviewed=True)
    gate.authorize(approval, head, tag, receipt, now)
    with path.open('rb') as source:
        approval['archive_sha256'] = hashlib.file_digest(source, 'sha256').hexdigest()
    gate.need(gate.repo() == (head, tag), 'Repository changed')
    gate.authorize(approval, head, tag, receipt, datetime.now(timezone.utc))
    root.mkdir(exist_ok=True)
    with (root / 'receipt.json').open('xb') as f:
        f.write(raw)
    with (root / 'approval.json').open('xb') as f:
        f.write(json.dumps(approval, indent=2).encode())
    print('Review private receipt.json and approval.json in', root)


if __name__ == '__main__':
    gate.TAG = gate.V2_TAG
    main()
