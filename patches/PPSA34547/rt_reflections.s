.intel_syntax noprefix
.text
.global reflection_low_helper
reflection_low_helper:
 and dword ptr [rdi+0x60], 0
 mov dword ptr [rdi+0x48], 1
 ret
