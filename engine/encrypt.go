package main

import (
	"bytes"
	"crypto/aes"
	"crypto/cipher"
	"crypto/rand"
	"crypto/sha256"
	"crypto/sha512"
	"encoding/binary"
	"encoding/hex"
	"fmt"
	"strings"
)

type pdfEncryption struct {
	key []byte
}

// encryptStrings encrypts literal and hexadecimal strings embedded in a PDF
// dictionary. PDF encryption covers strings as well as streams. Keeping this
// step here means bookmarks and metadata do not remain readable in an
// otherwise password-protected document.
func (e *pdfEncryption) encryptStrings(dict string) string {
	var out bytes.Buffer
	for i := 0; i < len(dict); {
		switch {
		case dict[i] == '(':
			start := i
			depth := 1
			i++
			for i < len(dict) && depth > 0 {
				if dict[i] == '\\' {
					i += 2
					continue
				}
				switch dict[i] {
				case '(':
					depth++
				case ')':
					depth--
				}
				i++
			}
			if depth != 0 {
				out.WriteString(dict[start:])
				break
			}
			inner, ok := decodePDFLiteral(dict[start+1 : i-1])
			if !ok {
				out.WriteString(dict[start:i])
				continue
			}
			out.WriteString("<")
			out.WriteString(hex.EncodeToString(e.encryptBytes(inner)))
			out.WriteString(">")
		case dict[i] == '<' && i+1 < len(dict) && dict[i+1] == '<':
			out.WriteString("<<")
			i += 2
		case dict[i] == '>' && i+1 < len(dict) && dict[i+1] == '>':
			out.WriteString(">>")
			i += 2
		case dict[i] == '<':
			end := bytes.IndexByte([]byte(dict[i+1:]), '>')
			if end < 0 {
				out.WriteByte(dict[i])
				i++
				continue
			}
			end += i + 1
			raw := strings.Map(func(r rune) rune {
				if r == ' ' || r == '\t' || r == '\r' || r == '\n' || r == '\f' {
					return -1
				}
				return r
			}, dict[i+1:end])
			decoded, err := hex.DecodeString(raw)
			if err != nil {
				out.WriteString(dict[i : end+1])
				i = end + 1
			} else {
				out.WriteString("<")
				out.WriteString(hex.EncodeToString(e.encryptBytes(decoded)))
				out.WriteString(">")
				i = end + 1
			}
		default:
			out.WriteByte(dict[i])
			i++
		}
	}
	return out.String()
}

// decodePDFLiteral converts the escapes emitted by pdfString back to bytes
// before encryption. It also accepts standard one-to-three digit octal escapes.
func decodePDFLiteral(s string) ([]byte, bool) {
	var out bytes.Buffer
	for i := 0; i < len(s); i++ {
		if s[i] != '\\' {
			out.WriteByte(s[i])
			continue
		}
		if i+1 >= len(s) {
			return nil, false
		}
		i++
		switch s[i] {
		case 'n':
			out.WriteByte('\n')
		case 'r':
			out.WriteByte('\r')
		case 't':
			out.WriteByte('\t')
		case 'b':
			out.WriteByte('\b')
		case 'f':
			out.WriteByte('\f')
		case '\n':
		case '\r':
			if i+1 < len(s) && s[i+1] == '\n' {
				i++
			}
		case '(', ')', '\\':
			out.WriteByte(s[i])
		default:
			if s[i] < '0' || s[i] > '7' {
				return nil, false
			}
			value := int(s[i] - '0')
			for n := 1; n < 3 && i+1 < len(s) && s[i+1] >= '0' && s[i+1] <= '7'; n++ {
				i++
				value = value*8 + int(s[i]-'0')
			}
			out.WriteByte(byte(value))
		}
	}
	return out.Bytes(), true
}

// permissionValue maps the unified permission flags into PDF /P bits.
// Reserved bits stay set as required by ISO 32000.
func permissionValue(o Options) uint32 {
	p := uint32(0xFFFFFFFC)
	if !o.AllowPrint {
		p &^= 1 << 2
	}
	if !o.AllowModify {
		p &^= 1 << 3
	}
	if !o.AllowCopy {
		p &^= 1 << 4
	}
	if !o.AllowAnnotate {
		p &^= 1 << 5
	}
	return p
}

func permissionsAreRestricted(o Options) bool {
	return !o.AllowPrint || !o.AllowCopy || !o.AllowModify || !o.AllowAnnotate
}

func newPDFEncryption(userPwd, ownerPwd string, perms uint32) (*pdfEncryption, *pdfObj, error) {
	u := []byte(userPwd)
	o := []byte(ownerPwd)
	if len(u) > 127 {
		u = u[:127]
	}
	if len(o) > 127 {
		o = o[:127]
	}
	randBytes := func(n int) []byte {
		b := make([]byte, n)
		if _, err := rand.Read(b); err != nil {
			return nil
		}
		return b
	}
	if len(o) == 0 {
		if len(u) > 0 {
			o = u
		} else {
			// An owner-only permission policy still needs a non-empty owner
			// credential. Keep it in memory and never expose it to the caller.
			o = randBytes(32)
			if o == nil {
				return nil, nil, fmt.Errorf("crypto random source unavailable")
			}
		}
	}
	fileKey := randBytes(32)
	uSalt, oSalt := randBytes(16), randBytes(16)
	if fileKey == nil || uSalt == nil || oSalt == nil {
		return nil, nil, fmt.Errorf("crypto random source unavailable")
	}
	uVal, uKey := uSalt[:8], uSalt[8:]
	oVal, oKey := oSalt[:8], oSalt[8:]

	uv := hashR6(u, uVal, nil)
	uValue := append(append(append([]byte{}, uv...), uVal...), uKey...)
	uTmpKey := hashR6(u, uKey, nil)
	ueValue := aesCBCNoPad(uTmpKey, make([]byte, 16), fileKey)

	ov := hashR6(o, oVal, uValue)
	oValue := append(append(append([]byte{}, ov...), oVal...), oKey...)
	oTmpKey := hashR6(o, oKey, uValue[:48])
	oeValue := aesCBCNoPad(oTmpKey, make([]byte, 16), fileKey)

	permsRandom := randBytes(4)
	if permsRandom == nil {
		return nil, nil, fmt.Errorf("crypto random source unavailable")
	}
	permsBlock := make([]byte, 16)
	binary.LittleEndian.PutUint32(permsBlock[0:4], perms)
	copy(permsBlock[4:8], []byte{0xff, 0xff, 0xff, 0xff})
	copy(permsBlock[8:12], []byte{'T', 'a', 'd', 'b'})
	copy(permsBlock[12:16], permsRandom)
	permsValue := aesECB(fileKey, permsBlock)

	hexStr := func(b []byte) string { return "<" + hex.EncodeToString(b) + ">" }
	dict := fmt.Sprintf(
		"<< /Filter /Standard /V 5 /R 6 /Length 256 "+
			"/CF << /StdCF << /Type /CryptFilter /CFM /AESV3 /Length 32 /AuthEvent /DocOpen >> >> "+
			"/StmF /StdCF /StrF /StdCF "+
			"/O %s /U %s /OE %s /UE %s /Perms %s /P %d >>\n",
		hexStr(oValue), hexStr(uValue), hexStr(oeValue), hexStr(ueValue),
		hexStr(permsValue), int32(perms))

	return &pdfEncryption{key: fileKey}, &pdfObj{dict: dict, skipEncrypt: true}, nil
}

func hashR6(password, salt, udata []byte) []byte {
	init := sha256.Sum256(join3(password, salt, udata))
	k := append([]byte{}, init[:]...)
	count := 0
	for {
		count++
		unit := join3(password, k, udata)
		k1 := bytes.Repeat(unit, 64)
		block, err := aes.NewCipher(k[:16])
		if err != nil {
			panic(err)
		}
		e := make([]byte, len(k1))
		cipher.NewCBCEncrypter(block, k[16:32]).CryptBlocks(e, k1)
		sum := 0
		for _, v := range e[:16] {
			sum += int(v)
		}
		switch sum % 3 {
		case 0:
			h := sha256.Sum256(e)
			k = append([]byte{}, h[:]...)
		case 1:
			h := sha512.Sum384(e)
			k = append([]byte{}, h[:]...)
		default:
			h := sha512.Sum512(e)
			k = append([]byte{}, h[:]...)
		}
		if count >= 64 && int(e[len(e)-1]) <= count-32 {
			break
		}
	}
	return k[:32]
}

func join3(a, b, c []byte) []byte {
	out := make([]byte, 0, len(a)+len(b)+len(c))
	out = append(out, a...)
	out = append(out, b...)
	out = append(out, c...)
	return out
}

func aesCBCNoPad(key, iv, data []byte) []byte {
	block, err := aes.NewCipher(key)
	if err != nil {
		panic(err)
	}
	out := make([]byte, len(data))
	cipher.NewCBCEncrypter(block, iv).CryptBlocks(out, data)
	return out
}

func aesECB(key, data []byte) []byte {
	block, err := aes.NewCipher(key)
	if err != nil {
		panic(err)
	}
	out := make([]byte, len(data))
	for i := 0; i < len(data); i += 16 {
		block.Encrypt(out[i:i+16], data[i:i+16])
	}
	return out
}

func (e *pdfEncryption) encryptStream(data []byte) []byte {
	return e.encryptBytes(data)
}

func (e *pdfEncryption) encryptBytes(data []byte) []byte {
	iv := make([]byte, 16)
	if _, err := rand.Read(iv); err != nil {
		panic(err)
	}
	pad := 16 - len(data)%16
	padded := make([]byte, 0, len(data)+pad)
	padded = append(padded, data...)
	padded = append(padded, bytes.Repeat([]byte{byte(pad)}, pad)...)
	block, err := aes.NewCipher(e.key)
	if err != nil {
		panic(err)
	}
	out := make([]byte, 16+len(padded))
	copy(out, iv)
	cipher.NewCBCEncrypter(block, iv).CryptBlocks(out[16:], padded)
	return out
}
