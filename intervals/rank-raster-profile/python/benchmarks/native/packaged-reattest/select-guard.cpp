#include "unrolled.hpp"
#include "order.hpp"
using Validate=bool(*)(std::span<const U>);
template<Validate check>RasterProfile guarded(const V&x,U w){
    if(!check(x))throw std::invalid_argument("expected nondecreasing keys");
    return rank_raster_profile(x,w);
}
inline const std::map<std::string,Checked> guard_registry={
    {"checked-scalar",verify_return<guarded<check_sorted::scalar>>},
    {"checked-reduction",verify_return<guarded<check_sorted::reduction>>},
    {"checked-neighbors",verify_return<guarded<check_sorted::neighbors>>},
    {"checked-carry",verify_return<guarded<check_sorted::carry>>},
};
