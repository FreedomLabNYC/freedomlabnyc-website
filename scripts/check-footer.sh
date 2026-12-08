#!/bin/bash
# Pre-push checks for committed pages: shared footer and link-preview tags.
# Run before pushing: bash scripts/check-footer.sh
# With --fix, adds the missing footer placeholder.
#
# The footer is compiled into pages at build time (scripts/build-site.py
# replaces <div id="footer-placeholder"></div> with partials/footer.html), so
# that placeholder is what a page needs. js/footer.js no longer draws it.
#
# Only committed files are checked. The compiled _site/ folder and
# uncommitted drafts are skipped.

cd "$(git rev-parse --show-toplevel)" || exit 1

FIX=false
if [ "$1" = "--fix" ]; then FIX=true; fi

# --- Shared footer check ---
# A page that uses the shared nav is part of the site and needs the shared
# footer (or its own <footer>). Standalone pages with no shared nav, such as
# print documents, application forms and design studies, are left alone.
ERRORS=0
FIXED=0

while IFS= read -r file; do
    grep -q 'id="nav-placeholder"' "$file" || continue
    grep -q 'id="footer-placeholder"' "$file" && continue
    grep -q '<footer' "$file" && continue

    if [ "$FIX" = true ]; then
        sed -i '' 's|</body>|<div id="footer-placeholder"></div>\
</body>|' "$file"
        echo "  ✅ Added footer placeholder: $file"
        FIXED=$((FIXED + 1))
    else
        echo "  ❌ Uses the shared nav but has no footer placeholder: $file"
        ERRORS=$((ERRORS + 1))
    fi
done < <(git ls-files '*.html')

if [ "$FIX" = true ] && [ $FIXED -gt 0 ]; then
    echo ""
    echo "Fixed $FIXED file(s)."
elif [ $ERRORS -gt 0 ]; then
    echo ""
    echo "$ERRORS page(s) missing the shared footer. Run with --fix to add the placeholder."
    exit 1
else
    echo "  ✅ All site pages have the shared footer"
fi

# --- Link Preview Meta Tag Check ---
# Skipped: shared partials, the Google site-verification file, and generated
# slide decks. Event pages may use their own event image as the preview.
PREVIEW_ERRORS=0
DEFAULT_PREVIEW_IMAGE='https://freedomlab.nyc/static/img/FL%20Signature%20Rectangular2.png'

while IFS= read -r file; do
    case "$file" in
        partials/*|google*.html|*/deck/*) continue ;;
    esac

    for tag in 'og:title' 'og:description' 'og:image' 'twitter:card' 'twitter:title' 'twitter:description' 'twitter:image'; do
        if ! grep -q "$tag" "$file"; then
            echo "  ❌ Missing $tag: $file"
            PREVIEW_ERRORS=$((PREVIEW_ERRORS + 1))
        fi
    done

    case "$file" in
        events/*) continue ;;
    esac

    if ! grep -q "property=\"og:image\" content=\"$DEFAULT_PREVIEW_IMAGE\"" "$file"; then
        echo "  ❌ og:image is not the default Freedom Lab preview image: $file"
        PREVIEW_ERRORS=$((PREVIEW_ERRORS + 1))
    fi

    if ! grep -q "name=\"twitter:image\" content=\"$DEFAULT_PREVIEW_IMAGE\"" "$file"; then
        echo "  ❌ twitter:image is not the default Freedom Lab preview image: $file"
        PREVIEW_ERRORS=$((PREVIEW_ERRORS + 1))
    fi
done < <(git ls-files '*.html')

if [ $PREVIEW_ERRORS -gt 0 ]; then
    echo ""
    echo "$PREVIEW_ERRORS link preview meta tag issue(s). Every page needs OG/Twitter tags and the default rectangular Freedom Lab preview image."
    exit 1
else
    echo "  ✅ All pages have default link preview meta tags"
fi
