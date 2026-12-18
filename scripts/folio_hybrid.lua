-- Inserts a one-column opening section before the first level-1 heading so the
-- title block, abstract, and any opening paragraphs span the full page width
-- while the body flows in two columns on the same page.
--
-- Usage:
--   pandoc report.md \
--     --reference-doc=templates/folio-reference.docx \
--     --lua-filter=scripts/folio_hybrid.lua \
--     -o report.docx

-- Page geometry matches Theme("folio") in templates/build_reference.py (twips).
local PAGE_W = 11906
local PAGE_H = 16838
local MARGIN_X = 793   -- 1.4 cm
local MARGIN_Y = 850   -- 1.5 cm
local HDR_MAR = 425    -- 0.75 cm

local BREAK_XML = string.format([[
<w:p>
  <w:pPr>
    <w:spacing w:before="0" w:after="120" w:line="20" w:lineRule="exact"/>
    <w:sectPr>
      <w:headerReference r:id="rIdHeader" w:type="default"/>
      <w:headerReference r:id="rIdHeaderFirst" w:type="first"/>
      <w:footnotePr><w:numRestart w:val="continuous"/></w:footnotePr>
      <w:pgSz w:w="%d" w:h="%d"/>
      <w:pgMar w:top="%d" w:right="%d" w:bottom="%d" w:left="%d" w:header="%d" w:footer="%d" w:gutter="0"/>
      <w:cols w:space="708"/>
      <w:titlePg/>
      <w:docGrid w:linePitch="360"/>
    </w:sectPr>
  </w:pPr>
</w:p>
]], PAGE_W, PAGE_H, MARGIN_Y, MARGIN_X, MARGIN_Y, MARGIN_X, HDR_MAR, HDR_MAR)

function Pandoc(doc)
  if FORMAT ~= "docx" then
    return doc
  end

  local split_at = 1
  for i, blk in ipairs(doc.blocks) do
    if blk.t == "Header" and blk.level == 1 then
      split_at = i
      break
    end
  end

  table.insert(doc.blocks, split_at, pandoc.RawBlock("openxml", BREAK_XML))
  return doc
end
