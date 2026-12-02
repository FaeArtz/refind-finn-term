PY ?= python3
W  ?= 2560
H  ?= 1440

# only forward H to the generator if given on the command line, so
# `make gen W=1920` derives H as 16:9 and `make gen` uses the defaults
H_OPT := $(if $(filter command line,$(origin H)),$(H),)

.PHONY: gen preview all clean

## generate theme assets at a resolution, e.g. `make gen W=1920 H=1080`
gen:
	$(PY) src/gen.py $(W) $(H_OPT)

## rebuild the README preview from the current assets
preview:
	$(PY) src/preview.py

## generate assets and rebuild the preview
all: gen preview

## remove generated assets (regenerate with `make gen` or `git checkout`)
clean:
	rm -f background.png background-windows.png selection_big.png selection_small.png PREVIEW.png
	rm -f fonts/jetbrains-mono-*.png
	@echo "removed generated assets; run 'make gen' to recreate them"