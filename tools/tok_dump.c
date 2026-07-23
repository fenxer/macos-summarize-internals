// tok_dump: 用 CFStringTokenizer 转储真实句子边界与词元, 校准复刻器
// 用法: ./tok_dump <file>
#include <CoreFoundation/CoreFoundation.h>
#include <stdio.h>
#include <stdlib.h>

static void printEscapedRange(CFStringRef str, CFRange r) {
    for (CFIndex i = r.location; i < r.location + r.length; i++) {
        UniChar c = CFStringGetCharacterAtIndex(str, i);
        if (c == '\n') printf("\\n");
        else if (c == '\r') printf("\\r");
        else if (c == '\t') printf("\\t");
        else {
            char buf[8];
            CFStringRef s = CFStringCreateWithCharacters(NULL, &c, 1);
            CFIndex n = CFStringGetBytes(s, CFRangeMake(0,1), kCFStringEncodingUTF8, 0, false, (UInt8*)buf, 8, NULL);
            fwrite(buf, 1, n, stdout);
            CFRelease(s);
        }
    }
}

int main(int argc, char **argv) {
    FILE *f = fopen(argv[1], "rb");
    if (!f) return 1;
    fseek(f, 0, SEEK_END); long sz = ftell(f); fseek(f, 0, SEEK_SET);
    char *buf = malloc(sz + 1);
    if (fread(buf, 1, sz, f) != (size_t)sz) return 1;
    buf[sz] = 0; fclose(f);
    CFStringRef text = CFStringCreateWithCString(NULL, buf, kCFStringEncodingUTF8);
    CFRange full = CFRangeMake(0, CFStringGetLength(text));

    CFStringTokenizerRef tk = CFStringTokenizerCreate(NULL, text, full, kCFStringTokenizerUnitSentence, NULL);
    CFStringTokenizerTokenType t;
    int i = 0;
    while ((t = CFStringTokenizerAdvanceToNextToken(tk)) != kCFStringTokenizerTokenNone) {
        CFRange r = CFStringTokenizerGetCurrentTokenRange(tk);
        printf("SENT %d [%ld,%ld] ", i++, (long)r.location, (long)r.length);
        printEscapedRange(text, r);
        printf("\n");
    }
    CFRelease(tk);

    tk = CFStringTokenizerCreate(NULL, text, full, kCFStringTokenizerUnitWord, NULL);
    i = 0;
    while ((t = CFStringTokenizerAdvanceToNextToken(tk)) != kCFStringTokenizerTokenNone) {
        CFRange r = CFStringTokenizerGetCurrentTokenRange(tk);
        printf("WORD %d [%ld,%ld] ", i++, (long)r.location, (long)r.length);
        printEscapedRange(text, r);
        printf("\n");
    }
    CFRelease(tk);
    CFRelease(text); free(buf);
    return 0;
}
