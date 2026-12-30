# focus_studio.ps1 - bring Roblox Studio to the front, maximized, on this screen (called by studio.py record).
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class W32 {
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int c);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool BringWindowToTop(IntPtr h);
  [DllImport("user32.dll")] public static extern void keybd_event(byte k, byte s, uint f, UIntPtr e);
}
"@
$p = Get-Process RobloxStudioBeta -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowHandle -ne 0 } | Select-Object -First 1
if (-not $p) { Write-Output "Roblox Studio window not found"; exit 1 }
$h = $p.MainWindowHandle
[W32]::keybd_event(0x12, 0, 0, [UIntPtr]::Zero)      # tap Alt: Windows then allows the focus change
[W32]::keybd_event(0x12, 0, 2, [UIntPtr]::Zero)
[W32]::ShowWindow($h, 3) | Out-Null                    # SW_MAXIMIZE
[W32]::BringWindowToTop($h) | Out-Null
[W32]::SetForegroundWindow($h) | Out-Null
Write-Output "Studio in front: $($p.MainWindowTitle)"
