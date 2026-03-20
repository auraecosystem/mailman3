# TODO.md: Progress Tracking for MR fix/388-domain-deletion-postfix

## Overall Task
Improve test for domain deletion to verify MTA routing table cleanup (Postfix transport maps updated) and add NEWS item.

## Steps (Approved Plan)
- [x] Step 1: Edit src/mailman/model/tests/test_domain.py
  - ✓ Replaced `test_domain_deletion_uses_remove_list_lifecycle_hook` with `test_domain_deletion_updates_postfix_transport_maps`
  - ✓ Uses test_aliases.py pattern: tempdir, LMTP('regex'), create domain/lists, regenerate/assert files have entries, delete domain, regenerate/assert entries gone.
- [x] Step 2: Edit src/mailman/docs/NEWS.rst
  - ✓ Added entry under new 3.3.12 "Bugs fixed": "Domain deletion now triggers MTA transport map cleanup... (MR !XXX, issue #388)"
- [ ] Step 3: Commit changes: git add . && git commit -m "fix: improve test to verify MTA routing table cleanup and add NEWS item"
- [ ] Step 4: Push: git push origin fix/388-domain-deletion-postfix
- [ ] Step 5: Complete task

## Current Progress
✓ test_domain.py and NEWS.rst updated. Ready for Step 3: Commit & Push.



