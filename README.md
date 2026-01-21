# c

`c` is a simple calculator that respects order of operations for quick math in the terminal.


<table>
<tr>
<th>Without verbose flag</th>
<th>With verbose (-v) flag</th>
</tr>
<tr>
<td>

```text
c 516 - 200 + 4 / 2
318
```
</td>
<td>

```text
c -v 516 - 200 + 4 / 2
516 - 200 = 316
4 / 2 = 2.0
316 + 2.0 = 318.0
```
</td>
</tr>
</table>

## Features
- Fast startup (approximately ~17ms on a Apple M3)
- Verbose mode (using `c -v <expression>`) to show the expression being evaluated step by step
- Sane installer script (using `uv`)
- No dependencies for running (if run as a script)

### Installation
[build.py](./build.py) can be used to build and install `c` to your system.

```bash
python3 build.py install
```
## LICENSE
See [LICENSE](./LICENSE)

tldr: MIT license

