# we strip the obsoleted entries from the template, otherwise they are naively copied in
*.po: messages.pot
	msgattrib --no-obsolete $< | msgmerge -U $@ -

TRANSLATABLE:=${shell grep -rl '[^_]_(' ../.. }

messages.pot: $(TRANSLATABLE)
	pygettext -k_ -kN_ -o $@ $^
