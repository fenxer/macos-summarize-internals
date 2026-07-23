// P2b: 词干决定性测试 —— 词干ON预期 s0 名次=2; 词干OFF预期 s0 名次=4
#include <CoreServices/CoreServices.h>
#include <stdio.h>

int main(void) {
    SKSummaryRef s = SKSummaryCreateWithString(CFSTR(
        "Zebra quokka. "
        "Runs aardvark. "
        "Running wombat. "
        "Jaguar ocelot cheetah."));
    CFIndex ns = SKSummaryGetSentenceCount(s);
    printf("sentences=%ld\n", (long)ns);
    long ro[8], is[8], ps[8];
    CFIndex got = SKSummaryGetSentenceSummaryInfo(s, ns, ro, is, ps);
    printf("indexInSummary: ");
    for (long i = 0; i < got; i++) printf("%ld ", is[i]);
    printf("\nrankOrder(与上面对齐): ");
    for (long i = 0; i < got; i++) printf("%ld ", ro[i]);
    printf("\n解读: 原句s0(Zebra)名次=%ld, s1(Runs)名次=%ld, s2(Running)名次=%ld, s3(Jaguar)名次=%ld\n",
           ro[0], ro[1], ro[2], ro[3]);
    CFRelease(s);
    return 0;
}
