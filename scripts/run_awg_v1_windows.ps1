# Windows PC reproducibility launcher for AWG block-level native BC7 v1b.
# Run from repository root with Git, CMake, VS2022 C++, Python 3.11.
# Original PNGs are read only. Results never overwrite a nonempty directory.
param(
    [ValidateSet("brick","fabric","metal","organic","stone","wood","all")]
    [string] $Material = "brick",
    [ValidateSet("train","validation","test","all")]
    [string] $Split = "train",
    [int] $Warmup = 1,
    [int] $Repeats = 3,
    [int] $Limit = 0,
    [string] $OutputRoot = "results/experiments/awg_v1b/windows_pc"
)
$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest
if (!(Test-Path "native/awg_v1/awg_block.cpp")) {
    throw "Run from WaveletBC7-Texture-Compression root"
}
foreach ($cmd in @("git","cmake","python")) {
    if (!(Get-Command $cmd -ErrorAction SilentlyContinue)) {
        throw "$cmd missing, install before executing"
    }
}
$Upstream = "b9438627eef73a1157e84201b6fa6eb2ffd6d9f0"
$External = Join-Path (Get-Location) "_external/bc7enc_rdo"
if (!(Test-Path "$External/.git")) {
    git clone --filter=blob:none https://github.com/richgel999/bc7enc_rdo.git $External
    if ($LASTEXITCODE -ne 0) { throw "Pinned upstream clone failed" }
}
git -C $External checkout $Upstream
if ($LASTEXITCODE -ne 0) { throw "Upstream checkout failed" }
$Actual = (git -C $External rev-parse HEAD).Trim()
if ($Actual -ne $Upstream) { throw "Unexpected upstream SHA: $Actual" }
$Configured = $false
$BuildDir = ""
# Windows runners can have VS2026 (generator 18) or VS2022 (generator 17).
# Try both without touching original source or prior build directories.
foreach ($Choice in @(
    @("Visual Studio 18 2026", "_build/awg_v1_vs18"),
    @("Visual Studio 17 2022", "_build/awg_v1_vs17")
)) {
    $Generator = $Choice[0]
    $CandidateDir = $Choice[1]
    cmake -S native/awg_v1 -B $CandidateDir -G $Generator -A x64 ("-DBC7ENC_ROOT=" + $External)
    if ($LASTEXITCODE -eq 0) {
        $Configured = $true
        $BuildDir = $CandidateDir
        Write-Output ("Using MSVC generator " + $Generator)
        break
    }
}
if (-not $Configured) {
    throw "No compatible Visual Studio 2026/2022 C++ toolchain was found. Install VS C++ components or choose a supported compiler."
}
cmake --build $BuildDir --config Release --parallel 2
if ($LASTEXITCODE -ne 0) { throw "MSVC compile failed" }
$NativeExe = Get-ChildItem $BuildDir -Filter "awg_block.exe" -Recurse -File | Select-Object -First 1
if ($null -eq $NativeExe) { throw "Native C++ executable missing after compilation" }
$Exe = $NativeExe.FullName
python -m pip install -r requirements.txt
if ($LASTEXITCODE -ne 0) { throw "Dependency installation failed" }
$Groups = if ($Material -eq "all") { @("brick","fabric","metal","organic","stone","wood") } else { @($Material) }
foreach ($Group in $Groups) {
    $Folder = Join-Path $OutputRoot ($Group + "_" + $Split)
    if ((Test-Path $Folder) -and (Get-ChildItem $Folder -Force | Measure-Object).Count -gt 0) {
        throw "Refusing to overwrite previous results at $Folder"
    }
    python -m scripts.run_awg_v1 --material $Group --split $Split --exe $Exe --output $Folder --warmup $Warmup --repeats $Repeats --limit $Limit
    if ($LASTEXITCODE -ne 0) { throw "AWG benchmark failed for $Group" }
}
Write-Output ("Benchmarked " + @($Groups).Count + " group(s); see " + $OutputRoot)
Write-Output "This is a local CPU comparison; test split is not a fresh independent dataset after v1."
