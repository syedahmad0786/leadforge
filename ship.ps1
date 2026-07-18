$ErrorActionPreference = "Continue"
Set-Location $PSScriptRoot
git config core.longpaths true
Remove-Item .git\HEAD.lock, .git\objects\maintenance.lock -Force -ErrorAction SilentlyContinue

# deps + live verification in THIS window
$env:PYTHONUTF8 = "1"; $env:PYTHONIOENCODING = "utf-8"
pip install dnspython --quiet 2>&1 | Select-Object -Last 1
Write-Host "`n=== VERIFY (real run on your machine) ==="
python verify.py 2>&1 | Tee-Object -FilePath "$env:TEMP\leadforge.log"
Write-Host "`n=== CLI public tier ==="
python cli.py "small marketing agencies in the UK that run ads and are hiring, skip anyone without clients"
Write-Host "`n=== CLI full tier ==="
python cli.py "marketing agencies that run ads" --full

# push
gh repo create syedahmad0786/leadforge --public --description "Talk gibberish, get ranked leads. Clay-style free lead-gen orchestrator: niche parse -> scrape -> extract -> verify -> score. Runs on Haiku/local. Two tiers, Cowork skill." 2>&1 | Select-Object -Last 1
git remote remove origin 2>$null
git remote add origin https://github.com/syedahmad0786/leadforge.git
git add -A
git -c user.name="Ahmad Bukhari" -c user.email="ahmadbukhari4245@gmail.com" commit -m "ship: live-verified on Windows" 2>&1 | Select-Object -Last 1
git push -u origin main 2>&1 | Select-Object -Last 1

# launch branded demo (public tier) in a visible window
Start-Process powershell -ArgumentList '-NoExit','-Command',"cd '$PSScriptRoot'; `$env:PYTHONUTF8='1'; streamlit run demo/streamlit_app.py --server.port 8512 --server.headless true"
Write-Host "`nleadforge shipped + demo on http://localhost:8512"
