CXX ?= g++
CXXFLAGS ?= -std=c++17 -O2 -Wall -Wextra -pedantic
delta: src/main.cpp src/core.hpp src/syntax.inc src/recursion.inc src/modules.inc src/namespaces.inc src/segments.inc src/grammar.inc src/session.inc src/templates.inc src/imports.inc src/proofs.inc src/inline.inc src/lines.inc src/terms.inc src/unfold.inc src/transfer.inc src/search.inc src/tactics.inc src/simp.inc src/translation.inc src/internalization.inc
	$(CXX) $(CXXFLAGS) src/main.cpp -o delta
test: delta
	python3 tests/test.py ./delta
test-lsp: delta
	python3 -B tests/lsp.py ./delta
clean:
	rm -f delta
.PHONY: test test-lsp clean
