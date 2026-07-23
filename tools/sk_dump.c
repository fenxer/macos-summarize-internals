// sk_dump: 对给定文本文件输出 SKSummary 的 ground truth
// 用法: ./sk_dump <file>
#include <CoreServices/CoreServices.h>
#include <stdio.h>
#include <stdlib.h>

static void printEscaped(CFStringRef str) {
    CFDataRef d = CFStringCreateExternalRepresentation(NULL, str, kCFStringEncodingUTF8, 0);
    const unsigned char *p = CFDataGetBytePtr(d);
    for (CFIndex i = 0; i < CFDataGetLength(d); i++) {
        unsigned char c = p[i];
        if (c == '\n') printf("\\n");
        else if (c == '\r') printf("\\r");
        else if (c == '\t') printf("\\t");
        else putchar(c);
    }
    CFRelease(d);
}

int main(int argc, char **argv) {
    if (argc < 2) { fprintf(stderr, "usage: sk_dump <file>\n"); return 1; }
    FILE *f = fopen(argv[1], "rb");
    if (!f) { fprintf(stderr, "cannot open %s\n", argv[1]); return 1; }
    fseek(f, 0, SEEK_END); long sz = ftell(f); fseek(f, 0, SEEK_SET);
    char *buf = malloc(sz + 1);
    if (fread(buf, 1, sz, f) != (size_t)sz) { fclose(f); return 1; }
    buf[sz] = 0; fclose(f);
    CFStringRef text = CFStringCreateWithCString(NULL, buf, kCFStringEncodingUTF8);
    SKSummaryRef s = SKSummaryCreateWithString(text);
    CFIndex n = SKSummaryGetSentenceCount(s);
    printf("N %ld\n", (long)n);
    if (n > 0) {
        long *ro = malloc(sizeof(long) * n), *is = malloc(sizeof(long) * n), *ps = malloc(sizeof(long) * n);
        CFIndex got = SKSummaryGetSentenceSummaryInfo(s, n, ro, is, ps);
        for (long i = 0; i < got; i++) printf("RANK %ld %ld\n", i, ro[i]);
        free(ro); free(is); free(ps);
        for (CFIndex i = 0; i < n; i++) {
            CFStringRef st = SKSummaryCopySentenceAtIndex(s, i);
            printf("SENT %ld ", (long)i);
            if (st) { printEscaped(st); CFRelease(st); }
            printf("\n");
        }
        for (CFIndex k = 1; k <= n && k <= 8; k++) {
            CFStringRef sum = SKSummaryCopySentenceSummaryString(s, k);
            printf("SUMMARY %ld ", (long)k);
            if (sum) { printEscaped(sum); CFRelease(sum); }
            printf("\n");
        }
    }
    CFRelease(s); CFRelease(text); free(buf);
    return 0;
}
