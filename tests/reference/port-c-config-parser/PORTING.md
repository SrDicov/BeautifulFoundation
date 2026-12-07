# Porting notes: config parser

## Behavior map

| C | Foundation | Notes |
| --- | --- | --- |
| `ConfigStatus` | `ConfigError` | The status integer becomes a typed enum. |
| `CONFIG_UNKNOWN_KEY` | `ConfigError.UnknownKey(key String)` | Carries the rejected key instead of only a code. |
| `CONFIG_INVALID_VALUE` | `ConfigError.InvalidValue(key String)` | Carries the rejected key. |
| `config_parse(const char *, Config *)` | `Parse(source String) Result<Config, ConfigError>` | The out-parameter becomes the `Ok` value. |
| `Config { width, height, verbose }` | `struct Config { width i32 height i32 verbose bool }` | `verbose` is a `bool`, not `int`. |
| `parse_number` | `parse.I32` | Parsing comes from `std.parse`. |
| `strchr` / `memchr` / `memcmp` | `text.Find` / `text.Slice` / `text.Equal` | Text handling comes from `std.text`. |

## Tests map

| C assertion | Foundation test |
| --- | --- |
| empty text uses 80/24/0 | `empty text uses the defaults` |
| `width=100` | `a single key overrides its default` |
| all three keys | `all keys override together` |
| later duplicate wins | `a later duplicate wins` |
| `bogus=1` | `an unknown key is rejected` |
| `width=0` | `width zero is rejected` |
| `height=4097` | `height above the limit is rejected` |
| `width=abc` | `a non-numeric value is rejected` |
| `verbose=2` | `verbose outside zero and one is rejected` |
| `width` | `a missing equals sign is rejected` |
| `=1` | `an empty key is rejected` |
| `width=` | `an empty value is rejected` |

## Deliberate differences

- The C parser returns a status code and leaves the caller to inspect `Config`. The Foundation
  port returns `Result<Config, ConfigError>`, so a rejected parse cannot be mistaken for a valid
  default configuration.
- The C error carries no key. The Foundation error includes the offending key so the caller can
  report it, which is why `UnknownKey` and `InvalidValue` take a `String` payload.
- C stores `verbose` as `int`; the port uses `bool` because the field has only two valid states and
  the parser rejects everything else.
- The C version caps an individual number at 1,000,000 in `parse_number` before the 1..4096 range
  check. The port relies on `parse.I32` overflow plus the same range check; the observable
  accept/reject result for the stated inputs is identical.
- C treats an empty segment between two `;` as skipped. The port does the same.
