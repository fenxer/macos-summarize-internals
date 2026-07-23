// P6b: 完整打印 got / indexInSummary / rankOrder
#include <CoreServices/CoreServices.h>
#include <stdio.h>
int main(void) {
    SKSummaryRef s = SKSummaryCreateWithString(CFSTR("alpha beta. alpha gamma. delta epsilon zeta."));
    CFIndex ns = SKSummaryGetSentenceCount(s);
    long ro[8] = {-9,-9,-9,-9,-9,-9,-9,-9}, is[8] = {-9,-9,-9,-9,-9,-9,-9,-9}, ps[8];
    CFIndex got = SKSummaryGetSentenceSummaryInfo(s, 3, ro, is, ps);
    printf("ns=%ld got=%ld\n", (long)ns, (long)got);
    printf("indexInSummary: %ld %ld %ld\n", is[0], is[1], is[2]);
    printf("rankOrder:      %ld %ld %ld\n", ro[0], ro[1], ro[2]);
    // 再要 1 句摘要看看输出
    CFStringRef sum = SKSummaryCopySentenceSummaryString(s, 2);
    char buf[512];
    CFStringGetCString(sum, buf, sizeof(buf), kCFStringEncodingUTF8);
    printf("2-sentence summary: [%s]\n", buf);
    CFRelease(sum);
    CFRelease(s);
    return 0;
}
