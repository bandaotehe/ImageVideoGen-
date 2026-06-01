<template>
  <div :class="classObj" class="app-wrapper">
    <div v-if="device==='mobile'&&sidebar.opened" class="drawer-bg" @click="handleClickOutside" />
    <sidebar v-if="!hideLayoutSidebar" class="sidebar-container" />
    <div class="main-container" :class="{ 'full-width': hideLayoutSidebar }">
      <div v-if="!hideLayoutSidebar" :class="{'fixed-header':fixedHeader}">
        <navbar />
      </div>
      <app-main />
    </div>
  </div>
</template>

<script>
import { Navbar, Sidebar, AppMain } from './components'
import ResizeMixin from './mixin/ResizeHandler'

export default {
  name: 'Layout',
  components: {
    Navbar,
    Sidebar,
    AppMain
  },
  mixins: [ResizeMixin],
  computed: {
    sidebar() {
      return this.$store.state.app.sidebar
    },
    device() {
      return this.$store.state.app.device
    },
    fixedHeader() {
      return this.$store.state.settings.fixedHeader
    },
    hideLayoutSidebar() {
      return this.$route.meta && this.$route.meta.hideLayoutSidebar
    },
    classObj() {
      return {
        hideSidebar: !this.sidebar.opened && !this.hideLayoutSidebar,
        openSidebar: this.sidebar.opened && !this.hideLayoutSidebar,
        withoutAnimation: this.sidebar.withoutAnimation,
        mobile: this.device === 'mobile',
        'fullscreen-layout': this.hideLayoutSidebar
      }
    }
  },
  methods: {
    handleClickOutside() {
      this.$store.dispatch('app/closeSideBar', { withoutAnimation: false })
    }
  }
}
</script>

<style lang="scss" scoped>
  @import "~@/styles/mixin.scss";
  @import "~@/styles/variables.scss";

  .app-wrapper {
    @include clearfix;
    position: relative;
    height: 100%;
    width: 100%;
    &.mobile.openSidebar{
      position: fixed;
      top: 0;
    }
  }
  .drawer-bg {
    background: #000;
    opacity: 0.3;
    width: 100%;
    top: 0;
    height: 100%;
    position: absolute;
    z-index: 999;
  }

  .fixed-header {
    position: fixed;
    top: 0;
    right: 0;
    z-index: 9;
    width: calc(100% - #{$sideBarWidth});
    transition: width 0.28s;
  }

  .hideSidebar .fixed-header {
    width: calc(100% - 54px)
  }

  .mobile .fixed-header {
    width: 100%;
  }

  .fullscreen-layout {
    .main-container {
      margin-left: 0;
    }
  }
</style>

<style lang="scss">
  // 全局样式：聊天等全屏页面隐藏侧边栏和导航后，内容区域占满全宽
  .fullscreen-layout {
    .main-container {
      margin-left: 0;
    }
  }
</style>
