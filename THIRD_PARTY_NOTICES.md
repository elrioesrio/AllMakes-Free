# Third-Party Notices

AllMakesFree's own source code is licensed under the MIT License (see `LICENSE`).
The Windows executable (`AllMakesFree.exe`) bundles the following third-party software, each under its own license.
Their copyright holders don't endorse AllMakesFree.

---

## Python
- **Used for:** the runtime bundled inside `AllMakesFree.exe`
- **License:** Python Software Foundation License Version 2
- **Copyright:** © 2001-present Python Software Foundation. All rights reserved.
- **Full license text:** https://docs.python.org/3/license.html

The bundled Python runtime may include components under their own licenses (for example zlib and libffi). Their notices are listed in the Python license document linked above.

## Tcl/Tk (via Python's tkinter)
- **Used for:** the graphical user interface
- **License:** Tcl/Tk License (BSD-style)
- **Copyright:** The Regents of the University of California, Sun Microsystems, Inc., Scriptics Corporation, ActiveState Corporation and other parties
- **Full license text:** https://www.tcl.tk/software/tcltk/license.html

## pySerial
- **Used for:** communicating with the OBD-II adapter's COM port
- **License:** BSD 3-Clause License
- **Copyright:** © 2001-2020 Chris Liechti. All rights reserved.

```
Redistribution and use in source and binary forms, with or without
modification, are permitted provided that the following conditions are met:

1. Redistributions of source code must retain the above copyright notice, this
   list of conditions and the following disclaimer.
2. Redistributions in binary form must reproduce the above copyright notice,
   this list of conditions and the following disclaimer in the documentation
   and/or other materials provided with the distribution.
3. Neither the name of the copyright holder nor the names of its contributors
   may be used to endorse or promote products derived from this software
   without specific prior written permission.

THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS"
AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE
IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE
DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT HOLDER OR CONTRIBUTORS BE LIABLE
FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL
DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR
SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER
CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY,
OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE
OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.
```
- **Project:** https://github.com/pyserial/pyserial

## PyInstaller
- **Used for:** packaging the app into a single `.exe` (its bootloader is included in the executable)
- **License:** GNU General Public License v2 or later, **with a special bootloader exception**. The exception lets you distribute executables built with PyInstaller under any license, including MIT. AllMakesFree doesn't modify PyInstaller.
- **Copyright:** © 2010-present PyInstaller Development Team
- **Full license text:** https://github.com/pyinstaller/pyinstaller/blob/develop/COPYING.txt

---

## Standards and protocols
OBD-II / SAE J1979 parameter definitions and the ELM327 command set are publicly documented industry interfaces. AllMakesFree implements them independently; it doesn't contain any manufacturer's proprietary software, calibration files, security algorithms, or service-manual text.
