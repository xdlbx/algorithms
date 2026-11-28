Feature: Count allowed alignments of fixed-width bins
  A caller with sorted observation times counts the origins for which every bin stays within its occupancy cap.

  Scenario Outline: Count phases independently of coordinate wrap and repetition
    Given unsigned keys "<keys>"
    When "<counter>" counts phases for width <width> and capacity <cap>
    Then exactly <answer> phases fit
    And the input array is unchanged

    Examples:
      | counter              | keys                                     | width                | cap | answer               |
      | Phase Window Counter | 0, 1                                     | 4                    | 1   | 1                    |
      | Anchor Mask Counter  | 0, 1                                     | 4                    | 1   | 1                    |
      | Phase Window Counter | 5, 5, 5                                  | 65                   | 2   | 0                    |
      | Anchor Mask Counter  | 5, 5, 5                                  | 65                   | 2   | 0                    |
      | Phase Window Counter | 18446744073709551552, 18446744073709551615 | 18446744073709551615 | 1   | 63                   |
      | Anchor Mask Counter  | 18446744073709551552, 18446744073709551615 | 18446744073709551615 | 1   | 63                   |
      | Phase Window Counter | 0, 80, 4293, 4373, 10000                  | 4093                 | 1   | 0                    |
      | Anchor Mask Counter  | 0, 80, 4293, 4373, 10000                  | 4093                 | 1   | 0                    |
      | Phase Window Counter |                                          | 18446744073709551615 | 1   | 18446744073709551615 |
      | Anchor Mask Counter  |                                          | 18446744073709551615 | 1   | 18446744073709551615 |
