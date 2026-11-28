#pragma once
#include "controls.hpp"
using Expected=std::vector<std::pair<std::size_t,U>>;
using Checked=bool(*)(const V&,U,const Expected&);
template<auto F>bool verify_return(const V& x,U w,const Expected& ref){
    const auto result=F(x,w);if(result.size()!=ref.size())return false;
    for(std::size_t i=0;i<ref.size();i++)if(std::size_t(result[i].first)!=ref[i].first || result[i].second!=ref[i].second)return false;return true;
}
inline const std::map<std::string,Checked> registry={
  {"rank-max",verify_return<rank_raster_profile>},{"rank-branch",verify_return<rank_bench::model<9,0>>},{"rank-tile",verify_return<rank_bench::model<0,1>>},{"rank-slide",verify_return<rank_bench::model<0,2>>},
  {"hist-prefix",verify_return<rank_bench::model<1,0>>},{"hist-tile",verify_return<rank_bench::model<1,1>>},
  {"bank4",verify_return<rank_bench::model<4,0>>},{"bank8",verify_return<rank_bench::model<8,0>>},{"narrow-bank4",verify_return<rank_bench::model<14,0>>},{"narrow-bank8",verify_return<rank_bench::model<18,0>>},
  {"sorted-fill",verify_return<rank_bench::model<2,0>>},{"sorted-block8",verify_return<rank_bench::model<10,0>>},{"cursor-merge",verify_return<rank_bench::model<3,0>>},
  {"run-hist",verify_return<rank_bench::model<6,0>>},{"run-block8",verify_return<rank_bench::model<7,0>>},
  {"rolling-hist",verify_return<rank_bench::model<1,3>>},{"rolling-bank4",verify_return<rank_bench::model<4,3>>},
  {"rank-hit",verify_return<ranked>},{"aligned-prune",verify_return<aligned<true>>},{"unpruned",verify_return<aligned<false>>},
  {"component-prune",verify_return<components>},{"threshold-windows",verify_return<window_filter>},{"event-sweep",verify_return<moves>},
  {"static-hist",verify_return<static_hist>},{"sliding-envelope",verify_return<envelope>},{"certified-profile",verify_return<certificates>},{"direct",verify_return<direct>},
};
