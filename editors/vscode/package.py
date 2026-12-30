"""Build a local VSIX with only Python's standard library."""
import json
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

folder = Path(__file__).resolve().parent
root = folder.parents[1]
pkg = json.loads((folder / "package.json").read_text(encoding="utf-8"))
out = root / "build" / f"{pkg['name']}-{pkg['version']}.vsix"
out.parent.mkdir(exist_ok=True)
manifest = f"""<PackageManifest Version="2.0.0" xmlns="http://schemas.microsoft.com/developer/vsx-schema/2011">
<Metadata>
<Identity Language="en-US" Id="{pkg['name']}" Version="{pkg['version']}" Publisher="{pkg['publisher']}"/>
<DisplayName>{pkg['displayName']}</DisplayName>
<Description>{pkg['description']}</Description>
<Categories>Programming Languages</Categories>
<Properties>
<Property Id="Microsoft.VisualStudio.Code.Engine" Value="{pkg['engines']['vscode']}"/>
<Property Id="Microsoft.VisualStudio.Code.ExtensionKind" Value="workspace"/>
</Properties>
</Metadata>
<Installation><InstallationTarget Id="Microsoft.VisualStudio.Code"/></Installation>
<Dependencies/>
<Assets><Asset Type="Microsoft.VisualStudio.Code.Manifest" Path="extension/package.json" Addressable="true"/></Assets>
</PackageManifest>"""
types = """<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="vsixmanifest" ContentType="text/xml"/>
<Default Extension="json" ContentType="application/json"/>
<Default Extension="html" ContentType="text/html"/>
<Default Extension="py" ContentType="text/plain"/>
<Default Extension="txt" ContentType="text/plain"/>
<Default Extension="js" ContentType="text/javascript"/>
</Types>"""
with ZipFile(out, "w", ZIP_DEFLATED) as bundle:
    bundle.writestr("[Content_Types].xml", types)
    bundle.writestr("extension.vsixmanifest", manifest)
    bundle.write(folder / "language-configuration.json", "extension/language-configuration.json")
    for file in ("package.json", "extension.js", "client.js", "math.js", "mathjax.js", "MathJax-LICENSE.txt", "web/index.html", "web/panel.js", "web/manual.js", "web/words.js"):
        bundle.write(folder / file, "extension/" + file)
    bundle.write(root / "src/lsp.py", "extension/lsp.py")
    for name in ("katex.min.js", "KaTeX-LICENSE.txt"):
        bundle.write(folder / "web" / name, "extension/web/" + name)
print(out)
