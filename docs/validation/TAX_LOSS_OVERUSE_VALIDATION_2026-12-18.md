# Tax-loss overuse validation target

This temporary validation branch is based on PR #97 head `0c053785b20c3d6375daa9526febdd36b4bee0e7`.

The application source and tests are unchanged from that head. This file exists only to create a push event on the supported `feat/**` workflow trigger so CI can validate the same code tree plus this documentation-only marker.

The regression rejects any `tax_loss_used` amount above the opening loss pool or current positive EBIT, without a positive epsilon allowance. The test case exceeds the available amount by `5e-10` and must fail validation.
